# PPRP MRV Portal

## Private GitHub Codespaces preview

Open a codespace on main. Wait for the Python dependencies to install, then run the following in the terminal.

    python pprp/app.py

Open port 5051 from Ports and keep its visibility Private. The first run creates an empty local database. Sign in as admin with the initial password printed in that terminal. Keep the terminal open. Codespaces is for development and can stop when idle. Use synthetic data only.

## Local setup

    python -m pip install -r pprp/requirements.txt
    python pprp/app.py

Open http://127.0.0.1:5051 in a browser. Windows users can launch Start-PPRP.cmd after installing dependencies.

## Private data

The repository excludes weather.db, spreadsheets, scans, location data, source documents, GRM correspondence and report templates. Existing local files remain in place. A clean checkout can run without those files. Map views need pprp/project.json and pprp/jps.json. Document generation requires original templates in pprp/grm_files and pprp/inspection-template.docx. Keep these outside Git. Never replace an existing database with a preview database.

The local development server is for private testing. A shared service requires a production Python server, HTTPS, access controls and persistent backed-up storage.
