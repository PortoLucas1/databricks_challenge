# Tax Services Cross-Sales — Databricks Asset Bundle

Databricks Asset Bundle for a **cross-sales** use case: a tax services company helping other companies reduce tax implications. The bundle includes sample data, a job to load it into Unity Catalog, and a **Databricks App** with **Genie** embedded for:

1. **Showing 3 similar customers** to the one selected  
2. **Suggesting 3 products** the sales team can propose to those customers  

---

## What’s in this bundle

| Item | Description |
|------|-------------|
| **5 CSV datasets** | `data/` — customers, products, subscriptions, customer attributes, product recommendations |
| **Unity Catalog** | Schema `main.cross_sales` and volume `cross_sales_data` for raw CSVs |
| **Job** | `[Cross-Sales] Ingest CSV to Delta` — loads the 5 CSVs into Delta tables in `main.cross_sales` |
| **App** | `cross-sales-genie-app` — Streamlit app with Genie embedded (chat UI that calls the Genie API) |

---

## 1. Prerequisites

- Databricks workspace with Unity Catalog and AI/BI Genie enabled  
- [Databricks CLI](https://docs.databricks.com/en/dev-tools/cli/index.html) installed and configured (`databricks configure` or `databricks auth login`)  
- A **Pro or Serverless SQL warehouse** (required for Genie)  

---

## 2. Deploy the bundle

1. **Set your workspace host** in `databricks.yml` under `targets.dev.workspace.host` (e.g. `https://adb-xxx.azuredatabricks.net` or `https://xxx.cloud.databricks.com`).

2. **Validate and deploy:**
   ```bash
   databricks bundle validate
   databricks bundle deploy -t dev
   ```

3. **Upload the CSV data** into the volume so the job can read it:
   - In Databricks: **Catalog Explorer** → **main** → **cross_sales** → **cross_sales_data** (volume).
   - Upload the 5 files from the local `data/` folder:  
     `customers.csv`, `products.csv`, `customer_subscriptions.csv`, `customer_attributes.csv`, `product_recommendations.csv`.

4. **Run the ingest job** once:
   - **Workflows** → **Jobs** → **\[Cross-Sales] Ingest CSV to Delta** → **Run now**.  
   This creates (or overwrites) the tables: `customers`, `products`, `customer_subscriptions`, `customer_attributes`, `product_recommendations` in `main.cross_sales`.

---

## 3. Create a Genie space and connect the app

1. **Create a Genie space** (AI/BI Genie in the workspace):
   - Go to **AI/BI Genie** and create a new space (e.g. “Cross-Sales”).
   - Attach your **Pro or Serverless SQL warehouse**.
   - Add the cross-sales tables (e.g. from `main.cross_sales`: `customers`, `products`, `customer_subscriptions`, `customer_attributes`, `product_recommendations`).
   - Add sample questions / descriptions so Genie understands the domain (e.g. “Find similar customers by industry and segment”, “Suggest products for a customer”).

2. **Copy the Genie space ID** from the space’s URL or settings.

3. **Set the variable and redeploy** so the app uses this space:
   - In `databricks.yml`, set `variables.genie_space_id.default` to that space ID, **or**
   - Use a target-specific override, e.g. in a `resources.yml` or in `targets.dev.variables.genie_space_id`.
   Then run:
   ```bash
   databricks bundle deploy -t dev
   ```

4. **App permissions:**  
   The app’s service principal must be able to:
   - Use the Genie space (e.g. **CAN RUN**), and  
   - Query the underlying tables (e.g. **USE CATALOG**, **USE SCHEMA**, **SELECT** on `main.cross_sales`).  
   Grant these in Unity Catalog and on the Genie space as needed.

---

## 4. Run the Cross-Sales app

- Open **Apps** in the workspace, find **cross-sales-genie-app**, and open it.  
- In the app you can:
  - Select a customer (or leave “None” and refer to a customer by name in your question).
  - Type a question (e.g. “Show 3 similar customers to Acme Manufacturing and suggest 3 products we can offer them”) or use the sidebar suggestions.
  - Click **Send to Genie**. Genie answers using the cross-sales tables in its space.

The app embeds **Genie** via the Databricks Genie API (no iframe): it sends your prompt to the Genie space and displays the response in the Streamlit UI.

---

## 5. CSV datasets (summary)

| File | Purpose |
|------|--------|
| `customers.csv` | Companies: id, name, industry, revenue_bucket, employee_count, country, segment, tenure |
| `products.csv` | Tax products: id, name, category, description, target_segment, typical value |
| `customer_subscriptions.csv` | Which customers have which products (active subscriptions) |
| `customer_attributes.csv` | Tax complexity, international ops, entity count, primary tax concern |
| `product_recommendations.csv` | Pre-computed suggestions: customer_id, recommended_product_id, reason, propensity_score |

These support Genie queries for “3 similar customers” (e.g. by industry, segment, revenue) and “3 products to suggest” (from recommendations and subscriptions of similar customers).

---

## 6. Project layout

```
tko_challenge/
├── databricks.yml          # Bundle config (schema, volume, job, app, genie_space_id variable)
├── README.md
├── data/
│   ├── customers.csv
│   ├── products.csv
│   ├── customer_subscriptions.csv
│   ├── customer_attributes.csv
│   └── product_recommendations.csv
├── src/
│   └── load_cross_sales_data.py   # Job script: CSV → Delta in main.cross_sales
└── app/
    ├── app.yaml            # Streamlit command + GENIE_SPACE_ID from resource
    ├── app.py              # Streamlit UI + Genie API (start_conversation_and_wait / create_message_and_wait)
    └── requirements.txt    # streamlit, databricks-sdk
```

---

## 7. Optional: run ingest from bundle data path

The ingest job first tries to read from the volume `main.cross_sales.cross_sales_data`. If you prefer the job to read from the bundle’s `data/` path (e.g. after syncing the bundle to a repo), set the job task’s environment so the script can resolve the bundle root, or point `CROSS_SALES_VOLUME_PATH` to the volume path and keep using the volume.
