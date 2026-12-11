#pragma once

#include <array>
#include <cstdint>
#include "party_constants.h"

namespace Wayfarer
{
    struct AliasSyncSnapshot
    {
        std::uint32_t follower{}, marker{}, seat{}, gather{}, social{};
        std::int32_t handoff{};

        bool operator==(const AliasSyncSnapshot&) const = default;
    };

    using AliasSyncSnapshotSet = std::array<AliasSyncSnapshot, PARTY_CAPACITY>;

    // The controller owns synchronization. A slow VM keeps one request outstanding;
    // completion acknowledges its captured state, so later changes stay dirty.
    class AliasSyncQueue
    {
      public:
        static constexpr std::uint32_t AllSlots = (1U << PARTY_CAPACITY) - 1;

        [[nodiscard]] std::uint32_t DirtySlots(const AliasSyncSnapshotSet& latest,
                                               std::uint32_t workMask = 0) const
        {
            auto dirty = static_cast<std::uint32_t>(workMask & AllSlots);
            for (std::size_t slot = 0; slot < latest.size(); ++slot) {
                const auto bit = static_cast<std::uint32_t>(1u << slot);
                if (!(validSlots & bit) || latest[slot] != acknowledged[slot]) {
                    dirty |= bit;
                }
            }
            return dirty;
        }

        [[nodiscard]] std::uint64_t Begin(const AliasSyncSnapshotSet& latest, std::uint32_t slots)
        {
            slots &= AllSlots;
            if (Pending() || !slots) {
                return 0;
            }
            captured = latest;
            pendingSlots = slots;
            pendingTicket = NextTicket();
            return pendingTicket;
        }

        // True means this is the outstanding request's completion. An interrupted
        // pass may have changed some aliases, so invalidate all selected slots.
        bool Complete(std::uint64_t ticket, bool success)
        {
            if (!ticket || ticket != pendingTicket) {
                return false;
            }
            if (success) {
                for (std::size_t slot = 0; slot < captured.size(); ++slot) {
                    const auto bit = static_cast<std::uint32_t>(1u << slot);
                    if (pendingSlots & bit) {
                        acknowledged[slot] = captured[slot];
                    }
                }
                validSlots |= pendingSlots;
            }
            else {
                validSlots &= static_cast<std::uint32_t>(~pendingSlots);
            }
            pendingSlots = 0;
            pendingTicket = 0;
            return true;
        }

        void Reset()
        {
            validSlots = 0;
            pendingSlots = 0;
            pendingTicket = 0;
            NextTicket(); // Save-load callbacks cannot complete a new request.
        }

        [[nodiscard]] bool Pending() const { return pendingTicket != 0; }

      private:
        std::uint64_t NextTicket()
        {
            if (++serial == 0) {
                ++serial;
            }
            return serial;
        }

        AliasSyncSnapshotSet acknowledged{};
        AliasSyncSnapshotSet captured{};
        std::uint32_t validSlots{}, pendingSlots{};
        std::uint64_t serial{}, pendingTicket{};
    };
} // namespace Wayfarer
