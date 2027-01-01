# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic QEMU template only: give the retained adapter its console alias."""
import re

SERIAL0 = 'serial0 = "/soc@0/geniqup@9c0000/serial@99c000";'

def ensure_serial0(dts):
    # dtc -O dts renders aliases as a flat root child. Do not silently
    # accept ambiguous/malformed input: it would fail later in the shim.
    nodes = list(re.finditer(r'(?m)^([ \t]*)aliases[ \t]*\{([^{}]*)\};', dts))
    if len(nodes) > 1:
        raise ValueError("QEMU template: ambiguous aliases nodes")
    if nodes:
        node = nodes[0]
        body = node.group(2)
        props = list(re.finditer(r'(?m)^([ \t]*)serial0[ \t]*=[ \t]*"[^"]*"[ \t]*;', body))
        if len(props) > 1 or (not props and re.search(r'\bserial0\s*=', body)):
            raise ValueError("QEMU template: unsupported serial0 alias")
        if props:
            prop = props[0]
            body = body[:prop.start()] + prop.group(1) + SERIAL0 + body[prop.end():]
        else:
            body = "\n" + node.group(1) + "\t" + SERIAL0 + body
        return dts[:node.start(2)] + body + dts[node.end(2):]
    if re.search(r'\baliases\s*\{', dts):
        raise ValueError("QEMU template: unsupported aliases layout")
    root = re.search(r'(?m)^/[ \t]*\{', dts)
    if not root:
        raise ValueError("QEMU template: no root node")
    close = dts.rfind("};")
    if close < root.end():
        raise ValueError("QEMU template: no root closure")
    # Properties must precede subnodes; append as the last root child.
    return dts[:close] + "\taliases {\n\t\t" + SERIAL0 + "\n\t};\n" + dts[close:]
