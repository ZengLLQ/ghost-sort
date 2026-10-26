"""Settings and configuration management service."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

from ghostsort.domain.models import OrganizationRule
from ghostsort.storage.repositories import RuleRepository, SettingsRepository
from ghostsort.utils.resource_paths import get_resource_path


class SettingsService:
    """Manages application settings, defaults, and custom organization rules."""

    def __init__(self, settings_repo: SettingsRepository, rule_repo: RuleRepository):
        self.settings_repo = settings_repo
        self.rule_repo = rule_repo
        self._ensure_defaults()

    def get_setting(self, key: str, default: Any = None) -> Any:
        return self.settings_repo.get(key, default)

    def set_setting(self, key: str, value: Any):
        self.settings_repo.set(key, value)

    def list_rules(self) -> List[OrganizationRule]:
        return self.rule_repo.list_rules()

    def save_rule(self, rule: OrganizationRule):
        self.rule_repo.save_rule(rule)

    def delete_rule(self, rule_id: str):
        self.rule_repo.delete_rule(rule_id)

    def _ensure_defaults(self):
        """Seed default rules and settings if the repository is empty."""
        existing_rules = self.rule_repo.list_rules()
        if not existing_rules:
            config_rules_file = get_resource_path("config/default_rules.json")
            if config_rules_file.exists():
                try:
                    with open(config_rules_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        for r_dict in data:
                            rule = OrganizationRule.from_dict(r_dict)
                            self.rule_repo.save_rule(rule)
                except Exception:
                    pass

        # Ensure default settings
        config_settings_file = get_resource_path("config/default_settings.json")
        if config_settings_file.exists():
            try:
                with open(config_settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for k, v in data.items():
                        if self.settings_repo.get(k) is None:
                            self.settings_repo.set(k, v)
            except Exception:
                pass
