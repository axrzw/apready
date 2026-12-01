#pragma once
#include "timeapi.h"
#include <cstdio>
#include <ctime>
using HANDLE = void*; union LARGE_INTEGER { long long QuadPart; };
#define FALSE 0
#define INFINITE 0
#define CREATE_WAITABLE_TIMER_HIGH_RESOLUTION 0
#define TIMER_ALL_ACCESS 0
inline HANDLE CreateWaitableTimerExW(void*, void*, int, int) { return nullptr; }
inline int SetWaitableTimer(HANDLE, LARGE_INTEGER*, int, void*, void*, int) { return 0; }
inline int WaitForSingleObject(HANDLE, int) { return 0; }
#define sscanf_s sscanf
inline int fopen_s(FILE** f, const char* n, const char* m) { *f = std::fopen(n, m); return *f ? 0 : 1; }
