# Local Infrastructure ($0 Rule)

This project runs 100% locally with zero paid cloud services:
1. **Python 3.11+** + **FastAPI** (`services/api`)
2. **PostgreSQL** (local installation on Windows/Linux; schema in `kitchen-data-factory/database/migrations/001_initial_schema.sql`)
3. **Expo / Android Studio** (local Android emulator or USB device for R1/R4)
