# Change Proposal: refactor-features-music

## Why

`features/music` currently mixes UI callbacks, playback orchestration, queue rules, persistence access, and AI recommendation triggers across `cog.py`, `core/player.py`, and `ui/*`. This raises change risk and makes the player logic difficult to reason about.

## What Changes

- Extract pure state and queue navigation rules into a dedicated domain package
- Shrink `core/player.py` so it stops owning pure domain behavior
- Establish a phased refactor path for later service and use-case extraction

## Scope

In scope for the first implementation slice:
- Domain package creation
- Migration of state/types/result enums
- Migration of queue navigation and rebuild rules
- Import updates with behavior preservation

Out of scope for this slice:
- Full UI/use-case refactor
- Playlist service extraction
- Recommendation trigger centralization
- New functionality

## Rollback Plan

If playback behavior regresses, revert the new domain extraction and restore queue logic ownership to `core/player.py` while keeping the backlog and openspec artifacts.

## Affected Modules

- `features/music/types.py`
- `features/music/core/player.py`
- `features/music/cog.py`
- `features/music/ui/*`
- new `features/music/domain/*`
