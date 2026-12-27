// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include <cstdint>
#include <algorithm>
namespace TuxOS {
constexpr std::uint64_t MiB = 1024ULL * 1024;
constexpr std::uint64_t GiB = 1024 * MiB;
// Reserve every sparse image's still-unallocated logical commitment first.
// Also leave a backing filesystem safety reserve and room for later accounts.
constexpr std::uint64_t newHomeCapacity(std::uint64_t total, std::uint64_t available,
                                        std::uint64_t outstanding)
{
    const auto reserve = std::max(512 * MiB, total / 20);
    if (available > total || outstanding > available || available - outstanding <= reserve)
        return 0;
    const auto free = available - outstanding - reserve;
    // Integer arithmetic avoids overflow and rounding beyond available space.
    const auto size = ((free / 10 * 7 + (free % 10) * 7 / 10) / MiB) * MiB;
    return size >= GiB ? size : 0;
}
}
