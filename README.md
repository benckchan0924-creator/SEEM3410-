# SEEM3410-
# Revised Shenzhen Bay study
Install Python dependencies with python -m pip install -r requirements.txt. Run python final_report.py in the extracted directory. Export the resulting SEEM3410_Final_Submission.docx with Word or with soffice --headless --convert-to pdf SEEM3410_Final_Submission.docx. The submitted PDF was exported with LibreOffice.
 
model.py implements the event engine. run.py and report.py reproduce the original pilot and reference experiments. merge_report.py creates the revised document from base.docx (the original narrative and layout), reproduces the supplementary scenarios, and verifies the official daily counts. followup.py generates 512 fresh three-policy rosters according to design.txt. The deterministic outputs include results.csv, supplement.csv, confirmation.csv, queue_profile.png and staffing.png. Editing model parameters requires reviewing the prose and tables before exporting a new study.

The official_october_rows.csv file is the complete Shenzhen Bay departure extract for October 2026 from https://www.immd.gov.hk/opendata/eng/transport/immigration_clearance/statistics_on_daily_passenger_traffic.csv . departures.csv contains the matching ISO dates and totals. No manual-session observations are bundled or claimed. 

Reproduce the full paper from the extracted ZIP directory:
1. Install the pinned dependencies: python -m pip install -r requirements.txt
2. Generate the final Word report and simulation outputs: python final_report.py
3. Export the final PDF: soffice --headless --convert-to pdf SEEM3410_Final_Submission.docx

Pilot seeds are 100–123, initial evaluation seeds are 10000–10059, and confirmation seeds are 40000–40511. design.txt records the confirmation rules. final_report.py applies the final wording, citations and table formatting to the rebuilt report.
