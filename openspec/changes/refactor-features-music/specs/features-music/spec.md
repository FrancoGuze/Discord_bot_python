# Specification Delta: features.music refactor — Phase 6 (slim cog to composition root)

## ADDED Requirements

### Requirement: Cog as composition root only

`cog.py` MUST act exclusively as a composition root — wiring services, use cases, and Discord command registration. It SHALL NOT contain business logic, state mutation beyond initialization, or direct orchestration of use case results.

#### Scenario: Cog initializes services and state
- **Given** the Music cog is loaded
- **When** `__init__` runs
- **Then** it SHALL create `PlayerState`, `MusicPlayerService`, and `PlaylistRepository` instances
- **And** it SHALL NOT perform any business logic beyond initialization

#### Scenario: Cog command handlers delegate without orchestration
- **Given** a Discord command is invoked by a user
- **When** the command handler in `cog.py` receives the interaction
- **Then** it SHALL delegate to `ui/commands.py` and return the result
- **And** it SHALL NOT contain conditional branching beyond result routing

### Requirement: Validators belong to the application layer

Validation functions (`is_user_in_vc`, `is_bot_in_vc`, `validate_interaction`, `validate_and_respond`) are application-layer concerns and MUST be accessible from use cases without going through the cog.

#### Scenario: Use cases call validators directly
- **Given** a use case needs to validate user/bot voice channel state
- **When** it calls a validator
- **Then** it SHALL import from `app/validators` directly
- **And** it SHALL NOT call `cog.validate_and_respond()` as an indirection layer

#### Scenario: Cog delegates validation to app layer
- **Given** the cog needs to validate an interaction
- **When** `validate_and_respond` is called
- **Then** the method on the cog SHALL delegate to `app/validators.validate_and_respond`
- **And** the cog SHALL NOT own the validation logic

### Requirement: Recommendation orchestration moves from cog to commands layer

The AI recommendation trigger logic in `cog.load_playlist` belongs in the UI commands layer alongside the use case invocation, not in the composition root.

#### Scenario: Load playlist command handles recommendation trigger
- **Given** a playlist is loaded via the `load_playlist` command
- **When** the use case returns success
- **Then** the command handler in `ui/commands.py` SHALL trigger `ensure_recommendations()` if appropriate
- **And** `cog.py` SHALL NOT contain recommendation orchestration logic