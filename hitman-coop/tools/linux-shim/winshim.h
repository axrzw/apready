// Test-only POSIX stand-ins for the few Winsock names Socket.cpp uses (not part of the mod).
#pragma once
#include <arpa/inet.h>
#include <cerrno>
#include <fcntl.h>
#include <ifaddrs.h>
#include <netdb.h>
#include <netinet/in.h>
#include <sys/ioctl.h>
#include <sys/socket.h>
#include <unistd.h>
using SOCKET = int; using u_long = unsigned long; using BOOL = int; using DWORD = unsigned int;
struct WSADATA {};
#define MAKEWORD(a, b) 0
#define INVALID_SOCKET (-1)
#define WSAEMSGSIZE EMSGSIZE
#define IOC_VENDOR 0
#define _WSAIOW(a, b) 0
inline int WSAStartup(int, WSADATA*) { return 0; }
inline int WSAGetLastError() { return errno; }
inline int closesocket(int s) { return close(s); }
inline int ioctlsocket(int s, unsigned long, u_long* nb) { return fcntl(s, F_SETFL, *nb ? O_NONBLOCK : 0); }
inline int WSAIoctl(int, int, void*, unsigned, void*, unsigned, DWORD*, void*, void*) { return 0; }
inline int getsockname_i(int s, sockaddr* a, int* l) { socklen_t x = *l; int r = ::getsockname(s, a, &x); *l = x; return r; }
inline int recvfrom_i(int s, char* b, int n, int f, sockaddr* a, int* l) {
    socklen_t x = *l; int r = (int)::recvfrom(s, b, n, f, a, &x); *l = x;
    if (r < 0 && errno == EWOULDBLOCK) errno = EAGAIN; return r; }
#define getsockname getsockname_i
#define recvfrom recvfrom_i
#define FALSE 0
