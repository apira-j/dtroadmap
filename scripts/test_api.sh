#!/usr/bin/env bash
# Manual endpoint checks with curl (start the API first: uvicorn api.main:app)
API=${API:-http://localhost:8000}
echo "--- health";        curl -s $API/health; echo
echo "--- pipeline-info"; curl -s $API/pipeline-info; echo
echo "--- validation error (expect 422)"
curl -s -o /dev/null -w "%{http_code}\n" -X POST $API/analyze -H "Content-Type: application/json" -d '{"business_text":"short"}'
echo "--- extract text from the bikeshop PDF"
curl -s -X POST $API/extract-text -F "file=@data/corpus/bikeshop_roadmap/DigitalProf-MKPeter-Digital-Roadmap-Template-Example-2024.pdf" | head -c 300; echo
