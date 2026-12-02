Import("env")

import os
import re

# Workaround for a NULL pointer dereference in the mDNS component of ESP-IDF
# (seen in ESP-IDF 4.3.2 and 4.4.7, fixed in newer versions of the component):
#
# _mdns_remove_scheduled_answer() reads q->answers->type without checking
# whether the answer list of a scheduled packet is empty. If a packet from
# another device arrives at the wrong moment, the mDNS task crashes with a
# LoadProhibited exception (EXCVADDR 0x00000004) and the module restarts.
#
# The script adds the missing NULL check to the mdns.c of the framework before
# it is compiled. It does nothing if the framework is already fixed.

VULNERABLE = re.compile(
    r"(mdns_out_answer_t \* a = q->answers;\s*)"
    r"if \(a->type == type && a->service == service->service\) \{"
)
FIXED = "if (a == NULL) { /* nothing left to remove */ } else if (a->type == type && a->service == service->service) {"


def patch_mdns(path):
    with open(path, "r", encoding="utf-8", newline="") as fp:
        source = fp.read()

    patched, count = VULNERABLE.subn(lambda m: m.group(1) + FIXED, source)

    if count == 0:
        return "unchanged"

    if count != 1:
        return "ambiguous"

    with open(path, "w", encoding="utf-8", newline="") as fp:
        fp.write(patched)

    return "patched"


framework_dir = env.PioPlatform().get_package_dir("framework-espidf")

if framework_dir:
    mdns_path = os.path.join(framework_dir, "components", "mdns", "mdns.c")

    if os.path.isfile(mdns_path):
        result = patch_mdns(mdns_path)
        if result == "patched":
            print("patch_mdns.py: added NULL check to mdns.c")
        elif result == "ambiguous":
            print("patch_mdns.py: WARNING: mdns.c contains the pattern more than once, not patched")
