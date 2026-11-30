.PHONY: install install-codex install-home-codex install-home-codex-minimal install-home-codex-core help test eval sync check-sync check-quint install-antigravity install-home-antigravity install-claude install-home-claude

help:
	@echo "Agentic Architecture Pattern - Antigravity, Claude Code & Codex Configurations"
	@echo ""
	@echo "Available Targets:"
	@echo "  make test                                        - Runs integration contract tests"
	@echo "  make eval                                        - Runs deterministic state transition evaluation"
	@echo "  make sync                                        - Generates 4-platform rules & Core 7 skills from single source"
	@echo "  make check-sync                                  - Checks 4-platform rules & Core 7 skills for drift (Exit 1 on drift)"
	@echo "  make check-quint                                 - Runs optional Quint typecheck & verify if quint is installed"
	@echo "  make install              DEST=/path/to/project  - Installs default (.agent) configs (Core 7)"
	@echo "  make install-antigravity  DEST=/path/to/project  - Installs Antigravity (.antigravity) configs"
	@echo "  make install-home-antigravity                    - Installs Antigravity configs to Home (~/.gemini/config/ & ~/.gemini/antigravity-cli/)"
	@echo "  make install-claude       DEST=/path/to/project  - Installs Claude Code (.claude) configs (Core 7)"
	@echo "  make install-home-claude                         - Installs Claude Code configs to Home (~/.claude/)"
	@echo "  make install-codex        DEST=/path/to/project  - Installs Codex (.codex) configs (Core 7)"
	@echo "  make install-home-codex-core                     - Installs Codex core configs to Home (~/.codex/) with AGENTS.md + skills + report-contract"
	@echo "  make install-home-codex                          - Installs Codex configs to Home (~/.codex/) with agents"
	@echo "  make install-home-codex-minimal                  - Installs Codex minimal configs to Home (~/.codex/)"
	@echo ""
	@echo "Example:"
	@echo "  make install-home-antigravity"

test:
	@python3 -m unittest discover -s tests/integration -v

eval:
	@python3 tests/evaluation/eval_harness.py

sync:
	@python3 tools/sync/sync_platforms.py

check-sync:
	@python3 tools/sync/sync_platforms.py --check

check-quint:
	@if command -v quint >/dev/null 2>&1; then \
		quint typecheck graph/canonical_graph.qnt && \
		quint verify --max-steps=10 --invariant=inv_all graph/canonical_graph.qnt; \
	else \
		echo "quint not installed; skipping optional Quint formal verification (install: npm i -g @informalsystems/quint)"; \
	fi

install:
	@if [ -z "$(DEST)" ]; then \
		echo "Error: DEST variable is required."; \
		echo "Usage: make install DEST=/path/to/target/project"; \
		exit 1; \
	fi
	@DEST_ABS=$$(realpath "$(DEST)" 2>/dev/null || echo ""); \
	if [ -z "$$DEST_ABS" ]; then echo "Error: DEST path '$(DEST)' is not resolvable."; exit 1; fi; \
	if [ -d "$$DEST_ABS/.agent" ] && [ -z "$(FORCE)" ]; then \
		echo "Warning: $$DEST_ABS/.agent already exists. Use FORCE=1 to overwrite."; exit 1; \
	fi; \
	echo "Installing .agent to $$DEST_ABS..."; \
	rm -rf "$$DEST_ABS/.agent"; \
	mkdir -p "$$DEST_ABS/.agent/skills"; \
	cp -f .agent/rules.md "$$DEST_ABS/.agent/"; \
	cp -f .agent/README.md "$$DEST_ABS/.agent/"; \
	cp -Rf .agent/skills/ "$$DEST_ABS/.agent/skills/"; \
	echo "Installation complete. Target project is now ready for Antigravity (.agent)."

install-codex:
	@if [ -z "$(DEST)" ]; then \
		echo "Error: DEST variable is required."; \
		echo "Usage: make install-codex DEST=/path/to/target/project"; \
		exit 1; \
	fi
	@DEST_ABS=$$(realpath "$(DEST)" 2>/dev/null || echo ""); \
	if [ -z "$$DEST_ABS" ]; then echo "Error: DEST path '$(DEST)' is not resolvable."; exit 1; fi; \
	if [ -d "$$DEST_ABS/.codex" ] && [ -z "$(FORCE)" ]; then \
		echo "Warning: $$DEST_ABS/.codex already exists. Use FORCE=1 to overwrite."; exit 1; \
	fi; \
	echo "Installing .codex to $$DEST_ABS..."; \
	rm -rf "$$DEST_ABS/.codex"; \
	mkdir -p "$$DEST_ABS/.codex/skills" "$$DEST_ABS/.codex/agents" "$$DEST_ABS/.codex/report-contract" "$$DEST_ABS/.codex/reports"; \
	cp -f .codex/AGENTS.md "$$DEST_ABS/.codex/"; \
	cp -f .codex/config.toml "$$DEST_ABS/.codex/"; \
	cp -Rf .codex/skills/ "$$DEST_ABS/.codex/skills/"; \
	cp -Rf .codex/agents/ "$$DEST_ABS/.codex/agents/"; \
	cp -Rf .codex/report-contract/ "$$DEST_ABS/.codex/report-contract/"; \
	echo "Installation complete. Target project is now ready for Codex."

install-home-codex-core:
	@echo "Installing Codex core configs to $(HOME)/.codex/..."
	@if [ -d "$(HOME)/.codex" ]; then \
		BACKUP_DIR="$(HOME)/.codex.backup.$$(date +%Y%m%d%H%M%S)"; \
		echo "Backing up existing $(HOME)/.codex to $$BACKUP_DIR..."; \
		cp -Rf "$(HOME)/.codex" "$$BACKUP_DIR"; \
	fi
	@rm -f "$(HOME)/.codex/AGENTS.md" "$(HOME)/.codex/config.toml"
	@rm -rf "$(HOME)/.codex/skills" "$(HOME)/.codex/agents" "$(HOME)/.codex/report-contract"
	@mkdir -p "$(HOME)/.codex/skills" "$(HOME)/.codex/report-contract" "$(HOME)/.codex/reports"
	@cp -f .codex/AGENTS.md "$(HOME)/.codex/"
	@cp -Rf .codex/skills/ "$(HOME)/.codex/skills/"
	@cp -Rf .codex/report-contract/ "$(HOME)/.codex/report-contract/"
	@echo "Core home installation complete. Codex is now globally configured with Antigravity (AGENTS.md + skills + report-contract)."

install-home-codex:
	@echo "Installing Codex configs to $(HOME)/.codex/..."
	@if [ -d "$(HOME)/.codex" ]; then \
		BACKUP_DIR="$(HOME)/.codex.backup.$$(date +%Y%m%d%H%M%S)"; \
		echo "Backing up existing $(HOME)/.codex to $$BACKUP_DIR..."; \
		cp -Rf "$(HOME)/.codex" "$$BACKUP_DIR"; \
	fi
	@rm -f "$(HOME)/.codex/AGENTS.md" "$(HOME)/.codex/config.toml"
	@rm -rf "$(HOME)/.codex/skills" "$(HOME)/.codex/agents" "$(HOME)/.codex/report-contract"
	@mkdir -p "$(HOME)/.codex/skills" "$(HOME)/.codex/agents" "$(HOME)/.codex/report-contract" "$(HOME)/.codex/reports"
	@cp -f .codex/AGENTS.md "$(HOME)/.codex/"
	@cp -f .codex/config.toml "$(HOME)/.codex/"
	@cp -Rf .codex/skills/ "$(HOME)/.codex/skills/"
	@cp -Rf .codex/agents/ "$(HOME)/.codex/agents/"
	@cp -Rf .codex/report-contract/ "$(HOME)/.codex/report-contract/"
	@echo "Home installation complete. Codex is now globally configured with Antigravity (AGENTS.md + skills + agents + report-contract)."

install-home-codex-minimal:
	@echo "Installing minimal Codex configs to $(HOME)/.codex/..."
	@if [ -d "$(HOME)/.codex" ]; then \
		BACKUP_DIR="$(HOME)/.codex.backup.$$(date +%Y%m%d%H%M%S)"; \
		echo "Backing up existing $(HOME)/.codex to $$BACKUP_DIR..."; \
		cp -Rf "$(HOME)/.codex" "$$BACKUP_DIR"; \
	fi
	@rm -f "$(HOME)/.codex/AGENTS.md" "$(HOME)/.codex/config.toml"
	@rm -rf "$(HOME)/.codex/skills" "$(HOME)/.codex/agents" "$(HOME)/.codex/report-contract"
	@mkdir -p "$(HOME)/.codex/skills" "$(HOME)/.codex/agents" "$(HOME)/.codex/report-contract" "$(HOME)/.codex/reports"
	@cp -f .codex/AGENTS.md "$(HOME)/.codex/"
	@cp -f .codex/config.toml "$(HOME)/.codex/"
	@cp -Rf .codex/skills/ "$(HOME)/.codex/skills/"
	@cp -Rf .codex/agents/ "$(HOME)/.codex/agents/"
	@cp -Rf .codex/report-contract/ "$(HOME)/.codex/report-contract/"
	@echo "Minimal home installation complete. Codex is now globally configured with Antigravity (AGENTS.md + skills + agents + report-contract)."

install-antigravity:
	@if [ -z "$(DEST)" ]; then \
		echo "Error: DEST variable is required."; \
		echo "Usage: make install-antigravity DEST=/path/to/target/project"; \
		exit 1; \
	fi
	@DEST_ABS=$$(realpath "$(DEST)" 2>/dev/null || echo ""); \
	if [ -z "$$DEST_ABS" ]; then echo "Error: DEST path '$(DEST)' is not resolvable."; exit 1; fi; \
	if [ -d "$$DEST_ABS/.antigravity" ] && [ -z "$(FORCE)" ]; then \
		echo "Warning: $$DEST_ABS/.antigravity already exists. Use FORCE=1 to overwrite."; exit 1; \
	fi; \
	echo "Installing .antigravity to $$DEST_ABS..."; \
	rm -rf "$$DEST_ABS/.antigravity"; \
	mkdir -p "$$DEST_ABS/.antigravity/workflows" "$$DEST_ABS/.antigravity/skills" "$$DEST_ABS/.antigravity/tools"; \
	cp -f .antigravity/ANTIGRAVITY.md "$$DEST_ABS/.antigravity/"; \
	cp -f .antigravity/GEMINI.md "$$DEST_ABS/.antigravity/"; \
	cp -f .antigravity/GEMINI.md "$$DEST_ABS/"; \
	cp -f .antigravity/hooks.json "$$DEST_ABS/.antigravity/"; \
	cp -Rf .antigravity/workflows/ "$$DEST_ABS/.antigravity/workflows/"; \
	cp -Rf .antigravity/skills/ "$$DEST_ABS/.antigravity/skills/"; \
	cp -Rf tools/ "$$DEST_ABS/.antigravity/tools/"; \
	find "$$DEST_ABS/.antigravity/tools" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true; \
	find "$$DEST_ABS/.antigravity/tools" -type f -name "*.pyc" -delete 2>/dev/null || true; \
	echo "Installation complete. Target project is now ready for Antigravity."

install-home-antigravity:
	@echo "Installing Antigravity configs to Home..."
	@if [ -d "$(HOME)/.gemini/config" ]; then \
		BACKUP_DIR="$(HOME)/.gemini/config.backup.$$(date +%Y%m%d%H%M%S)"; \
		echo "Backing up existing $(HOME)/.gemini/config to $$BACKUP_DIR..."; \
		cp -Rf "$(HOME)/.gemini/config" "$$BACKUP_DIR"; \
	fi
	@echo "1. Installing skills to $(HOME)/.gemini/config/skills/..."
	@rm -rf "$(HOME)/.gemini/config/skills"
	@mkdir -p "$(HOME)/.gemini/config/skills"
	@cp -Rf .antigravity/skills/ "$(HOME)/.gemini/config/skills/"
	@echo "2. Installing skills to $(HOME)/.gemini/antigravity-cli/skills/..."
	@rm -rf "$(HOME)/.gemini/antigravity-cli/skills"
	@mkdir -p "$(HOME)/.gemini/antigravity-cli/skills"
	@cp -Rf .antigravity/skills/ "$(HOME)/.gemini/antigravity-cli/skills/"
	@echo "3. Installing GEMINI.md and hooks.json to $(HOME)/.gemini/config/..."
	@cp -f .antigravity/GEMINI.md "$(HOME)/.gemini/config/"
	@cp -f .antigravity/hooks.json "$(HOME)/.gemini/config/"
	@echo "Home installation complete. Antigravity is now globally configured with skills, rules, and hooks."

install-claude:
	@if [ -z "$(DEST)" ]; then \
		echo "Error: DEST variable is required."; \
		echo "Usage: make install-claude DEST=/path/to/target/project"; \
		exit 1; \
	fi
	@DEST_ABS=$$(realpath "$(DEST)" 2>/dev/null || echo ""); \
	if [ -z "$$DEST_ABS" ]; then echo "Error: DEST path '$(DEST)' is not resolvable."; exit 1; fi; \
	if [ -d "$$DEST_ABS/.claude" ] && [ -z "$(FORCE)" ]; then \
		echo "Warning: $$DEST_ABS/.claude already exists. Use FORCE=1 to overwrite."; exit 1; \
	fi; \
	echo "Installing .claude to $$DEST_ABS..."; \
	rm -rf "$$DEST_ABS/.claude"; \
	mkdir -p "$$DEST_ABS/.claude/skills"; \
	cp -f .claude/CLAUDE.md "$$DEST_ABS/.claude/"; \
	cp -f .claude/CLAUDE.md "$$DEST_ABS/"; \
	cp -Rf .claude/skills/ "$$DEST_ABS/.claude/skills/"; \
	echo "Installation complete. Target project is now ready for Claude Code."

install-home-claude:
	@echo "Installing Claude Code configs to $(HOME)/.claude/..."
	@if [ -d "$(HOME)/.claude" ]; then \
		BACKUP_DIR="$(HOME)/.claude.backup.$$(date +%Y%m%d%H%M%S)"; \
		echo "Backing up existing $(HOME)/.claude to $$BACKUP_DIR..."; \
		cp -Rf "$(HOME)/.claude" "$$BACKUP_DIR"; \
	fi
	@rm -f "$(HOME)/.claude/CLAUDE.md"
	@rm -rf "$(HOME)/.claude/skills"
	@mkdir -p "$(HOME)/.claude/skills"
	@cp -f .claude/CLAUDE.md "$(HOME)/.claude/"
	@cp -Rf .claude/skills/ "$(HOME)/.claude/skills/"
	@echo "Home installation complete. Claude Code is now globally configured with Antigravity (CLAUDE.md + skills)."


