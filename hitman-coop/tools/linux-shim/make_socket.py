"""Writes a Linux copy of core/src/Socket.cpp for tests (Winsock names -> winshim.h, Tailscale via getifaddrs).
usage: python3 make_socket.py <upstream>/core/src/Socket.cpp <out.cpp>"""
import sys

src, out = sys.argv[1], sys.argv[2]
s = open(src).read()
s = s.replace("#include <winsock2.h>\n#include <ws2tcpip.h>\n#include <iphlpapi.h>\n", '#include "winshim.h"\n')
s = s.replace('#pragma comment(lib, "ws2_32.lib")\n#pragma comment(lib, "iphlpapi.lib")\n', "")
i = s.index("std::string LocalTailscaleAddress() {")
s = s[:i] + """std::string LocalTailscaleAddress() {
    ifaddrs* a = nullptr;
    std::string out;
    if (getifaddrs(&a) != 0)
        return {};
    for (auto* p = a; p; p = p->ifa_next) {
        if (!p->ifa_addr || p->ifa_addr->sa_family != AF_INET)
            continue;
        uint32_t ip = ntohl(reinterpret_cast<sockaddr_in*>(p->ifa_addr)->sin_addr.s_addr);
        if ((ip & 0xFFC00000u) == 0x64400000u) {
            out = Endpoint { ip, 0 }.ToString();
            out.resize(out.rfind(':'));
            break;
        }
    }
    freeifaddrs(a);
    return out;
}

} // namespace coop
"""
open(out, "w").write(s)
