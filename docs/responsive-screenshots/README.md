# Responsive screenshots

PNG captures at four viewports for visual comparison (desktop, laptop, tablet, mobile).

## How to generate

1. Install tooling (once):

   ```bash
   pip install playwright
   playwright install chromium
   ```

2. Start the dashboard (from repository root):

   ```bash
   streamlit run dashboard/app.py --server.port 8501
   ```

3. In another terminal:

   ```bash
   python3 scripts/capture_responsive_screenshots.py
   ```

If the default landing page is not Översikt, pass a path your Streamlit version uses, for example:

```bash
python3 scripts/capture_responsive_screenshots.py --path "Översikt"
```

Files are written here as `overview_<viewport>.png`.
****