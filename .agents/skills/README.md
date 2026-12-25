# Odoo Agent Skills

This directory contains reusable skills for agents that work on Odoo
projects. Each skill defines a focused workflow and links to the guidance it
needs. The collection covers code review, security auditing, implementation,
testing, and development environment management.

Learn more about the [Agent Skills format](https://agentskills.io).

## Installation

Install each skill directory under a skills path supported by your agent
framework. Common project-level paths include `.agents/skills/` and
`.claude/skills/`. Global installation paths vary by framework; consult its
documentation for the supported location.

Install the complete collection because the skills reference one another.

## Usage

Restart the agent session after installation. When asked to review code, the
agent should load `odoo-review/SKILL.md` and follow its instructions.
