# Advisor report generators

Rebuild the plain-language report and meeting notes in `advisor_shared_workspace/`.

```bash
.venv/bin/python scripts/advisor_report/figs.py "$PWD" /tmp/report_figs      # figures + numbers.json, read from results/
npm install docx@9.0.2                                                       # once, in any scratch folder
node scripts/advisor_report/report.js /tmp/report_figs "advisor_shared_workspace/Independent Study Report.docx"
node scripts/advisor_report/notes.js "advisor_shared_workspace/Weekly Research Notes.docx" "advisor_shared_workspace/Weekly Research Notes.md"
```

All numbers in the figures are read from the repository result files. Report text avoids hyphens and dashes on purpose (requested style).
