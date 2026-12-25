# new-machine-bootstrap Project Instructions

This repository bootstraps macOS machines and Linux development hosts using Ansible.

## Repo Shorthand

- `nmb` means `new-machine-bootstrap`.

## CRITICAL: Never Modify Files Outside This Repo

**When the working directory is this repo, any change you make on this machine must be made *in this repo*, not to deployed files in `~` or elsewhere.**

## Project Structure
- `macos` - Ruby bootstrap script for initial macOS setup
- `bin/setup` - One-time macOS system setup that requires sudo
- `bin/provision` - Universal provisioning entry point for macOS and Debian dev hosts
- `playbook.yml` - Main Ansible playbook
- `roles/common/` - Shared dotfiles, scripts, and AI tool configuration
- `roles/linux/` - Shared Debian configuration and package installation
- `roles/macos/` - macOS-specific configuration and applications
- `roles/dev_host/` - Linux dev host-specific configuration

## Role Architecture

**Common Role** (`roles/common/`):
- Shared dotfiles and shell config
- Helper scripts in `~/.local/bin`
- Claude and Codex configuration
- Repository cloning (`prezto`, `dotvim`, `vim-plug`)

**Linux Role** (`roles/linux/`):
- Debian packages and GitHub Release binaries
- tmux configuration and TPM management
- zsh default shell
- FZF integration

**macOS Role** (`roles/macos/`):
- Homebrew packages and casks
- macOS defaults and system preferences
- macOS-only helper scripts and tools

**Dev Host Role** (`roles/dev_host/`):
- tmux auto-launch for SSH sessions
- `~/projects` workspace setup
- project trust configuration for Claude

## Configuration Patterns
- Custom scripts are placed in `~/.local/bin/`
- API keys are stored in `~/.config/api-keys/` with `0600` permissions

## Code Style
- Ruby: Standard Ruby conventions, minimal comments
- Shell scripts: Executable, clear variable names
- Ansible: YAML with proper indentation and descriptive task names
- Templates: Use Ansible variables for paths and user info
- User input: In Ruby scripts, use `Readline.readline` instead of raw `$stdin.gets`

## Platform Detection
- **macOS**: `ansible_os_family == "Darwin"`
- **Linux dev host**: `ansible_os_family == "Debian"`

## Useful Commands
- `sudo flushdns` - Flush DNS cache on macOS without a password after `bin/setup`

## Important Notes

**macOS**:
- FileVault is required
- `bin/setup` handles one-time sudo operations
- `bin/provision` runs without sudo after setup

**Linux Dev Host**:
- Debian-based host
- headless/SSH-focused environment
- tmux attaches automatically for interactive SSH logins

**Shared**:
- Existing configurations are backed up before overwrite
- Roles are idempotent
- Templates use Jinja2 variable substitution
