"""Single-transfer mutually authenticated TLS worker-envelope transport.

No remote commands, database access, worker execution, or proof admission.
Operator-provisioned certificates, private addresses, and explicit approval.
The transported bytes remain untrusted mathematical data.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import socket
import ssl
import stat
import struct
import time

VERSION = "mathos-envelope-transport/v1"
MAGIC = b"MOSXFER1"
ACK = b"MOSACK01"
MAX_BYTES = 1024 * 1024
WALL_SECONDS = 30
HEX = re.compile(r"[0-9a-f]{64}\Z")
NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?\Z")
NETWORKS = tuple(ipaddress.IPv4Network(x) for x in
                 ("127.0.0.0/8","10.0.0.0/8","172.16.0.0/12","192.168.0.0/16"))


def _address(value):
    address = ipaddress.IPv4Address(value)
    if not any(address in network for network in NETWORKS):
        raise ValueError("explicit loopback or RFC1918 IPv4 address required")
    return str(address)


def _port(port):
    if type(port) is not int or not 1024 <= port <= 65535:
        raise ValueError("invalid transport port")
    return port


def _digest(value):
    if type(value) is not str or not HEX.fullmatch(value):
        raise ValueError("full lowercase SHA-256 required")
    return bytes.fromhex(value)


def _remaining(deadline):
    left = deadline-time.monotonic()
    if left <= 0:
        raise TimeoutError("transport deadline")
    return left


def _private_key(path):
    p = Path(path)
    if os.name != "posix":
        raise ValueError("POSIX private key permissions required")
    s = p.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_uid != os.geteuid()
            or s.st_mode & 0o077 or s.st_nlink != 1):
        raise ValueError("private regular key file required")
    return p


def _context(ca,cert,key,*,server):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.maximum_version = ssl.TLSVersion.TLSv1_3
    context.verify_mode = ssl.CERT_REQUIRED
    context.options |= ssl.OP_NO_COMPRESSION
    # Do not use default/system trust or an interactive password prompt.
    context.load_verify_locations(cafile=str(ca))
    context.load_cert_chain(str(cert),str(_private_key(key)),password=lambda: "")
    if server:
        context.num_tickets = 0
    else:
        context.check_hostname = True
    return context


def _tls(raw,context,deadline,peer_pin,*,server,server_name=None):
    raw.settimeout(_remaining(deadline))
    tls = context.wrap_socket(raw,server_side=server,server_hostname=server_name,
                              do_handshake_on_connect=False)
    try:
        tls.settimeout(_remaining(deadline))
        tls.do_handshake()
        cert = tls.getpeercert(binary_form=True)
        if not cert or not hmac.compare_digest(hashlib.sha256(cert).digest(),peer_pin):
            raise ValueError("peer certificate pin mismatch")
        return tls
    except BaseException:
        tls.close()
        raise


def _send(sock,data,deadline):
    sock.settimeout(_remaining(deadline))
    sock.sendall(data)


def _receive(sock,n,deadline):
    # n is fixed header/ack size or an already validated bounded payload size.
    parts=bytearray()
    while len(parts)<n:
        sock.settimeout(_remaining(deadline))
        chunk=sock.recv(min(n-len(parts),65536))
        if not chunk:
            raise ValueError("truncated transport frame")
        parts.extend(chunk)
    return bytes(parts)


def _payload(path):
    with Path(path).open("rb") as stream:
        raw=stream.read(MAX_BYTES+1)
    if not 1 <= len(raw) <= MAX_BYTES:
        raise ValueError("invalid envelope size")
    return raw


def _publish(path,raw):
    # Publish completed bytes without replacing an existing destination.
    # A private temporary sibling avoids exposing a partial destination file.
    import tempfile
    path=Path(path)
    fd,tmp=tempfile.mkstemp(prefix=".mathos-transfer-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(tmp,path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def _receipt(direction,raw):
    return {"version":VERSION,"direction":direction,"status":"transferred",
            "bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "tls":"TLSv1.3","peer_certificate_pinned":True,
            "envelope_authentication_performed":False,
            "central_proof_admitted":False,
            "scope":"transport only; not mathematical or independent verification"}


def send_file(*,address,port,server_name,ca,cert,key,peer_pin,source,expected_sha):
    address=_address(address)
    port=_port(port)
    if type(server_name) is not str or not NAME.fullmatch(server_name):
        raise ValueError("explicit certificate hostname required")
    pin=_digest(peer_pin)
    expected=_digest(expected_sha)
    raw=_payload(source)
    if not hmac.compare_digest(hashlib.sha256(raw).digest(),expected):
        raise ValueError("source digest mismatch")
    context=_context(ca,cert,key,server=False)
    deadline=time.monotonic()+WALL_SECONDS
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as conn:
        conn.settimeout(_remaining(deadline))
        conn.connect((address,port))
        with _tls(conn,context,deadline,pin,server=False,server_name=server_name) as tls:
            _send(tls,MAGIC+struct.pack("!I",len(raw))+expected+raw,deadline)
            if not hmac.compare_digest(_receive(tls,len(ACK)+32,deadline),ACK+expected):
                raise ValueError("transfer acknowledgement mismatch")
    return _receipt("send",raw)


def _accept_one(listener,*,context,peer_pin,destination,expected,deadline):
    listener.settimeout(_remaining(deadline))
    conn,_=listener.accept()
    with conn:
        with _tls(conn,context,deadline,peer_pin,server=True) as tls:
            header=_receive(tls,len(MAGIC)+4+32,deadline)
            if header[:len(MAGIC)]!=MAGIC:
                raise ValueError("unsupported transport frame")
            length=struct.unpack("!I",header[len(MAGIC):len(MAGIC)+4])[0]
            digest=header[-32:]
            if not 1 <= length <= MAX_BYTES or not hmac.compare_digest(digest,expected):
                raise ValueError("unexpected envelope size or identity")
            raw=_receive(tls,length,deadline)
            if not hmac.compare_digest(hashlib.sha256(raw).digest(),expected):
                raise ValueError("received digest mismatch")
            _remaining(deadline)
            _publish(destination,raw)
            # If the acknowledgement is lost, the file can exist even though
            # the sender reports failure. Reconcile digest; never overwrite.
            _send(tls,ACK+expected,deadline)
    return _receipt("receive",raw)


def receive_file(*,address,port,ca,cert,key,peer_pin,destination,expected_sha):
    address=_address(address)
    port=_port(port)
    pin=_digest(peer_pin)
    expected=_digest(expected_sha)
    if os.path.lexists(destination):
        raise FileExistsError("destination already exists")
    context=_context(ca,cert,key,server=True)
    deadline=time.monotonic()+WALL_SECONDS
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as listener:
        listener.bind((address,port))
        listener.listen(1)
        return _accept_one(listener,context=context,peer_pin=pin,
                           destination=destination,expected=expected,deadline=deadline)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("command",choices=("send","receive"))
    p.add_argument("--address",required=True)
    p.add_argument("--port",required=True,type=int)
    p.add_argument("--ca",required=True)
    p.add_argument("--cert",required=True)
    p.add_argument("--key",required=True)
    p.add_argument("--peer-pin",required=True)
    p.add_argument("--expected-sha256",required=True)
    p.add_argument("--file",required=True)
    p.add_argument("--server-name")
    p.add_argument("--approve-private-transfer",action="store_true")
    a=p.parse_args(argv)
    if not a.approve_private_transfer:
        p.error("explicit private transfer approval required")
    try:
        common=dict(address=a.address,port=a.port,ca=a.ca,cert=a.cert,key=a.key,
                    peer_pin=a.peer_pin,expected_sha=a.expected_sha256)
        if a.command=="send":
            receipt=send_file(**common,server_name=a.server_name,source=a.file)
        else:
            if a.server_name is not None:
                raise ValueError("server name only applies to sender")
            receipt=receive_file(**common,destination=a.file)
    except (OSError,ValueError,TypeError,OverflowError):
        print(json.dumps({"version":VERSION,"status":"transfer_failed",
                          "central_proof_admitted":False},sort_keys=True))
        return 1
    print(json.dumps(receipt,sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
