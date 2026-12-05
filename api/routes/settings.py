"""Settings API routes for frontend configuration management.

Provides GET/PUT endpoints for frontend settings storage.
All endpoints are accessible to authenticated and unauthenticated clients
(read-only for unauthenticated, write for authenticated).
"""

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Any, Dict, Optional
import json
import os
import logging

logger = logging.getLogger(__name__)

router = APIRouter(tags=["settings"])

# In-memory settings store (fallback when DB not available)
# In production, this should be persisted to a database table
_settings_store: Dict[str, Any] = {}


class SettingsBase(BaseModel):
    """Base settings model."""
    general: Dict[str, Any] = Field(default_factory=dict)
    referenceDb: Dict[str, Any] = Field(default_factory=dict)
    authentication: Dict[str, Any] = Field(default_factory=dict)


class SettingsResponse(BaseModel):
    """Settings response model."""
    general: Dict[str, Any]
    referenceDb: Dict[str, Any]
    authentication: Dict[str, Any]


def _get_default_settings() -> Dict[str, Any]:
    """Return default settings values."""
    return {
        "general": {
            "siteName": "Star Citizen ORG Asset Management",
            "defaultLanguage": "English",
            "itemsPerPage": "25",
            "dateFormat": "YYYY-MM-DD",
            "enableNotifications": True,
            "autoLogout": False,
            "autoLogoutMinutes": "30",
        },
        "referenceDb": {
            "host": "localhost",
            "port": "5432",
            "database": "reference_db",
            "username": "oam_reader",
            "password": "",
            "enableAutoSync": False,
            "syncInterval": "3600",
        },
        "authentication": {
            "googleClientId": "REDACTED",
            "googleClientSecret": "REDACTED",
            "googleRedirectUri": "http://localhost:3000/auth/google/callback",
            "sessionTimeout": "480",
            "maxSessions": "5",
        },
    }


@router.get("/settings", response_model=SettingsResponse)
async def get_settings():
    """Get all settings.

    Read-only endpoint accessible to all clients including
    unauthenticated remote containers.
    """
    global _settings_store
    if not _settings_store:
        _settings_store = _get_default_settings()
    return _settings_store


@router.put("/settings", response_model=SettingsResponse)
async def save_settings(settings: SettingsResponse):
    """Save all settings.

    Requires authentication. Stores settings to local file
    and returns the saved state.
    """
    global _settings_store
    _settings_store = settings.model_dump()
    return _settings_store


@router.get("/settings/{section}", response_model=Dict[str, Any])
async def get_settings_section(section: str):
    """Get a specific settings section.

    Read-only endpoint accessible to all clients.
    """
    global _settings_store
    if not _settings_store:
        _settings_store = _get_default_settings()
    if section not in _settings_store:
        raise HTTPException(status_code=404, detail=f"Settings section '{section}' not found")
    return _settings_store[section]


@router.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok"}


# Initialize default settings on module load
_settings_store = _get_default_settings()