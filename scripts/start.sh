#!/bin/sh
cd "$(dirname "$0")/.." && { [ -f .env ] || cp .env.example .env; } && docker compose up --build
