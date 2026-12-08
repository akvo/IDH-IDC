#!/bin/sh
set -e

python -m seeder.commodity "$@"
python -m seeder.business_unit "$@"
python -m seeder.profile_dropdowns "$@"
