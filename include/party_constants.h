#pragma once
#include <cstdint>
namespace Wayfarer
{
    // Walk With Me supports 20 companions. Slots 0-9 keep the original 0.3.1 package/global form IDs;
    // slots 10-19 use the 0x900 block. Every alias ID changed in the 20-slot layout:
    //   follower = slot (0-19), marker = 20 + slot, seat = 40 + slot, gather = 60 + slot.
    inline constexpr int PARTY_CAPACITY = 20;
    inline constexpr int LEGACY_PARTY_SLOTS = 10;

    // Local form ID of a per-slot record: `base` is the 0.3.1 family base (0x810, 0x820 ...).
    constexpr std::uint32_t SlotLocal(std::uint32_t base, int slot)
    {
        return slot < LEGACY_PARTY_SLOTS ? base + slot : base + 0x100 + (slot - LEGACY_PARTY_SLOTS);
    }

    constexpr std::uint32_t PackageLocal(int slot)
    {
        return slot < LEGACY_PARTY_SLOTS ? 0x800 + slot + (slot >= 5 ? 1 : 0) : 0x900 + (slot - LEGACY_PARTY_SLOTS);
    }
    constexpr std::uint32_t FollowerAlias(int slot)
    {
        return static_cast<std::uint32_t>(slot);
    }
    constexpr std::uint32_t MarkerAlias(int slot)
    {
        return 20 + static_cast<std::uint32_t>(slot);
    }
    constexpr std::uint32_t SandboxPackageLocal(int slot)
    {
        return SlotLocal(0x810, slot);
    }
    constexpr std::uint32_t SocialPackageLocal(int slot)
    {
        return SlotLocal(0x820, slot);
    }
    constexpr std::uint32_t SocialGlobalLocal(int slot)
    {
        return SlotLocal(0x830, slot);
    }
    constexpr std::uint32_t PosePackageLocal(int slot)
    {
        return SlotLocal(0x840, slot);
    }
    constexpr std::uint32_t SeatPackageLocal(int slot)
    {
        return SlotLocal(0x850, slot);
    }
    constexpr std::uint32_t PoseGlobalLocal(int slot)
    {
        return SlotLocal(0x860, slot);
    }
    constexpr std::uint32_t SeatAlias(int slot)
    {
        return 40 + static_cast<std::uint32_t>(slot);
    }
    constexpr std::uint32_t GatherAlias(int slot)
    {
        return 60 + static_cast<std::uint32_t>(slot);
    }
    constexpr std::uint32_t GatherPackageLocal(int slot)
    {
        return SlotLocal(0x870, slot);
    }
    inline constexpr std::uint32_t SANDBOX_GLOBAL = 0x80B;
} // namespace Wayfarer
