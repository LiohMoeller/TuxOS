// SPDX-License-Identifier: GPL-2.0-or-later
#include "../home_capacity.h"
using namespace TuxOS;
static_assert(newHomeCapacity(48557178880ULL,46419808256ULL,40160460800ULL-1029414912ULL) == 3402629120ULL);
static_assert(newHomeCapacity(48557178880ULL,7288754176ULL,0) == 3401580544ULL);
static_assert(newHomeCapacity(48557178880ULL,46419808256ULL,40160460800ULL-1029414912ULL) >= GiB);
static_assert(newHomeCapacity(48557178880ULL,7740964864ULL,40160460800ULL-1029414912ULL) == 0);
static_assert(newHomeCapacity(8*GiB,GiB,0) == 0);
static_assert(newHomeCapacity(8*GiB,8*GiB,8*GiB) == 0);
static_assert(newHomeCapacity(8*GiB,9*GiB,0) == 0);
static_assert(newHomeCapacity(8*GiB,3*GiB,GiB) >= GiB);
int main() { return 0; }
