
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from scipy import stats
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.metrics import mean_squared_error, r2_score, accuracy_score, classification_report

st.set_page_config(page_title="AXIOM | Universal Data Science", page_icon="◈", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 1.6rem; max-width: 1500px;}
.hero {padding: 1.35rem 1.5rem; border: 1px solid rgba(128,128,128,.25); border-radius: 18px;
background: linear-gradient(120deg, rgba(75,95,180,.14), rgba(20,160,150,.08)); margin-bottom: 1rem;}
.hero h1 {font-size: 2.5rem; letter-spacing: .12em; margin: 0;}
.hero p {margin: .25rem 0 0; opacity: .75;}
.small-muted {font-size: .85rem; opacity: .7;}
div[data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.22); padding: 12px; border-radius: 12px;}
</style>
<div class="hero">
<h1>◈ AXIOM</h1>
<p>Universal Data Science · No-code scientific analysis workspace</p>
</div>
""", unsafe_allow_html=True)

if "df" not in st.session_state:
    st.session_state.df = None
if "source_name" not in st.session_state:
    st.session_state.source_name = ""

with st.sidebar:
    st.markdown("## Workspace")
    page = st.radio("Navigate", ["Overview", "Ask AXIOM", "Visual Lab", "Statistics", "Model Studio", "Export"])
    st.divider()
    st.markdown("### Load data")
    uploaded = st.file_uploader("Upload CSV or Excel", type=["csv", "xlsx", "xls"])
    if uploaded is not None:
        try:
            if uploaded.name.lower().endswith(".csv"):
                loaded = pd.read_csv(uploaded)
            else:
                loaded = pd.read_excel(uploaded)
            st.session_state.df = loaded
            st.session_state.source_name = uploaded.name
            st.success(f"Loaded {uploaded.name}")
        except Exception as e:
            st.error(f"Could not read file: {e}")
    if st.button("Load sample dataset", use_container_width=True):
        rng = np.random.default_rng(12)
        n = 180
        temperature = rng.normal(24, 4, n)
        rainfall = np.maximum(0, rng.gamma(2.1, 18, n))
        humidity = np.clip(72 - .7*(temperature-24) + rng.normal(0, 8, n), 25, 100)
        growth = 2.5 + .11*temperature - .006*(temperature-24)**2 + .003*rainfall + rng.normal(0, .35, n)
        st.session_state.df = pd.DataFrame({
            "temperature_c": temperature.round(2),
            "rainfall_mm": rainfall.round(2),
            "humidity_pct": humidity.round(2),
            "growth_index": growth.round(3),
            "region": rng.choice(["North", "South", "East", "West"], n)
        })
        st.session_state.source_name = "sample_environmental_data.csv"
        st.rerun()
    st.caption("AXIOM 0.1 · Local prototype")

df = st.session_state.df

def require_data():
    if df is None:
        st.info("Load a CSV/Excel file or choose **Load sample dataset** in the sidebar to begin.")
        st.stop()

def numeric_cols(data):
    return data.select_dtypes(include=np.number).columns.tolist()

if page == "Overview":
    st.title("Your scientific workspace")
    if df is None:
        st.markdown("Upload a dataset or load the sample data to explore AXIOM.")
        c1, c2, c3 = st.columns(3)
        c1.markdown("### ◉ Data")
        c1.write("Import, inspect and clean tabular datasets.")
        c2.markdown("### ∑ Statistics")
        c2.write("Summaries, correlations and hypothesis tests.")
        c3.markdown("### ◈ Models")
        c3.write("Train baseline predictive models without code.")
        st.info("Tip: use **Load sample dataset** in the sidebar to explore the application immediately.")
    else:
        st.caption(f"Dataset: {st.session_state.source_name}")
        a,b,c,d = st.columns(4)
        a.metric("Rows", f"{len(df):,}")
        b.metric("Columns", f"{df.shape[1]:,}")
        c.metric("Missing cells", f"{int(df.isna().sum().sum()):,}")
        d.metric("Duplicate rows", f"{int(df.duplicated().sum()):,}")
        st.subheader("Data preview")
        st.dataframe(df.head(12), use_container_width=True)
        left, right = st.columns(2)
        with left:
            st.subheader("Column profile")
            profile = pd.DataFrame({
                "Type": df.dtypes.astype(str),
                "Missing": df.isna().sum(),
                "Unique": df.nunique(dropna=True)
            })
            st.dataframe(profile, use_container_width=True)
        with right:
            st.subheader("Missing values")
            miss = df.isna().sum().sort_values(ascending=False)
            miss = miss[miss > 0]
            if len(miss):
                st.plotly_chart(px.bar(x=miss.index, y=miss.values, labels={"x":"Column","y":"Missing cells"}), use_container_width=True)
            else:
                st.success("No missing values detected.")

elif page == "Ask AXIOM":
    st.title("Ask AXIOM")
    st.write("Describe what you want to investigate. AXIOM 0.1 maps common requests to transparent analytical workflows.")
    require_data()
    prompt = st.text_area("What would you like to know?", placeholder="Example: Show the relationship between temperature and growth, and fit a regression model.", height=110)
    if st.button("Analyse request", type="primary"):
        p = prompt.lower()
        nums = numeric_cols(df)
        if any(w in p for w in ["correlation", "relationship", "related", "associated"]):
            if len(nums) >= 2:
                st.subheader("Correlation analysis")
                corr = df[nums].corr(numeric_only=True)
                st.dataframe(corr.style.format("{:.3f}"), use_container_width=True)
                st.plotly_chart(px.imshow(corr, text_auto=".2f", aspect="auto", title="Correlation matrix"), use_container_width=True)
                st.caption("Pearson correlation measures linear association; it does not establish causation.")
            else:
                st.warning("At least two numeric columns are needed for correlation analysis.")
        elif any(w in p for w in ["distribution", "histogram", "spread"]):
            if nums:
                col = st.selectbox("Choose a numeric variable", nums, key="ask_hist")
                st.plotly_chart(px.histogram(df, x=col, marginal="box", title=f"Distribution of {col}"), use_container_width=True)
            else:
                st.warning("No numeric columns were found.")
        elif any(w in p for w in ["missing", "null", "empty", "incomplete"]):
            miss = df.isna().sum().sort_values(ascending=False)
            st.dataframe(miss.rename("Missing values"), use_container_width=True)
            st.info("Review missingness before choosing deletion or imputation; the right treatment depends on why values are missing.")
        elif any(w in p for w in ["summary", "describe", "statistics", "overview"]):
            st.dataframe(df.describe(include="all").T, use_container_width=True)
        elif any(w in p for w in ["outlier", "anomal"]):
            if nums:
                col = st.selectbox("Variable to inspect", nums, key="ask_outlier")
                x = df[col].dropna()
                q1, q3 = x.quantile(.25), x.quantile(.75)
                iqr = q3-q1
                out = df[(df[col] < q1-1.5*iqr) | (df[col] > q3+1.5*iqr)]
                st.metric("Potential IQR outliers", len(out))
                st.dataframe(out, use_container_width=True)
                st.caption("IQR flags are exploratory and do not prove that an observation is erroneous.")
            else:
                st.warning("No numeric columns were found.")
        else:
            st.warning("AXIOM 0.1 does not yet understand that request. Try asking for a summary, correlation, distribution, missing-value report or outlier inspection.")
    st.caption("Prototype note: this first release uses a transparent intent router, not a generative AI model. This keeps results reproducible and avoids pretending unsupported requests were analysed.")

elif page == "Visual Lab":
    st.title("Visual Lab")
    require_data()
    nums = numeric_cols(df)
    all_cols = df.columns.tolist()
    chart = st.selectbox("Visualisation", ["Scatter plot", "Histogram", "Box plot", "Line chart", "Bar chart"])
    if chart == "Scatter plot":
        if len(nums) < 2: st.warning("Scatter plots require at least two numeric columns.")
        else:
            x = st.selectbox("X axis", nums, index=0)
            y = st.selectbox("Y axis", [v for v in nums if v != x], index=0)
            color = st.selectbox("Colour by (optional)", ["None"] + [c for c in all_cols if c not in [x,y]])
            fig = px.scatter(df, x=x, y=y, color=None if color=="None" else color, trendline="ols")
            st.plotly_chart(fig, use_container_width=True)
    elif chart == "Histogram":
        col = st.selectbox("Variable", nums or all_cols)
        bins = st.slider("Bins", 5, 80, 25)
        st.plotly_chart(px.histogram(df, x=col, nbins=bins), use_container_width=True)
    elif chart == "Box plot":
        col = st.selectbox("Numeric variable", nums)
        group = st.selectbox("Group by (optional)", ["None"] + [c for c in all_cols if c != col])
        st.plotly_chart(px.box(df, x=None if group=="None" else group, y=col, points="outliers"), use_container_width=True)
    elif chart == "Line chart":
        x = st.selectbox("Horizontal axis", all_cols)
        y = st.selectbox("Measure", nums)
        st.plotly_chart(px.line(df.sort_values(x), x=x, y=y), use_container_width=True)
    else:
        cat = st.selectbox("Category", [c for c in all_cols if c not in nums] or all_cols)
        val = st.selectbox("Numeric measure", nums)
        agg = st.selectbox("Aggregation", ["Mean", "Sum", "Median", "Count"])
        if agg == "Count":
            plot = df.groupby(cat, dropna=False).size().reset_index(name="value")
        else:
            fn = {"Mean":"mean","Sum":"sum","Median":"median"}[agg]
            plot = df.groupby(cat, dropna=False)[val].agg(fn).reset_index(name="value")
        st.plotly_chart(px.bar(plot, x=cat, y="value", title=f"{agg} of {val} by {cat}"), use_container_width=True)

elif page == "Statistics":
    st.title("Statistical laboratory")
    require_data()
    nums = numeric_cols(df)
    tab1, tab2, tab3 = st.tabs(["Descriptive statistics", "Correlation", "Hypothesis test"])
    with tab1:
        st.dataframe(df.describe(include="all").T, use_container_width=True)
    with tab2:
        if len(nums) >= 2:
            method = st.selectbox("Correlation method", ["Pearson", "Spearman", "Kendall"])
            corr = df[nums].corr(method=method.lower())
            st.plotly_chart(px.imshow(corr, text_auto=".3f", title=f"{method} correlation"), use_container_width=True)
            st.dataframe(corr, use_container_width=True)
            st.caption("Correlation is not evidence of causation. Pearson measures linear association; Spearman and Kendall assess rank association.")
        else:
            st.info("At least two numeric columns are needed.")
    with tab3:
        st.write("Two-sample Welch t-test for comparing the means of two independent groups.")
        numeric = st.selectbox("Numeric outcome", nums)
        cats = [c for c in df.columns if df[c].nunique(dropna=True) == 2]
        if cats:
            group = st.selectbox("Two-group variable", cats)
            levels = df[group].dropna().unique().tolist()
            if len(levels) == 2:
                x1 = df.loc[df[group]==levels[0], numeric].dropna()
                x2 = df.loc[df[group]==levels[1], numeric].dropna()
                if st.button("Run Welch t-test"):
                    if len(x1)>1 and len(x2)>1:
                        res = stats.ttest_ind(x1, x2, equal_var=False)
                        st.metric("t statistic", f"{res.statistic:.4f}")
                        st.metric("p-value", f"{res.pvalue:.6g}")
                        st.write(f"Groups: {levels[0]} (n={len(x1)}) and {levels[1]} (n={len(x2)}).")
                        st.caption("Interpret the p-value alongside effect size, study design, assumptions and multiple-testing context.")
                    else: st.warning("Each group needs at least two non-missing observations.")
        else:
            st.info("A categorical column with exactly two observed groups is required.")

elif page == "Model Studio":
    st.title("Model Studio")
    require_data()
    st.write("Train a baseline regression or classification model through controls. This is a starting point, not an automated model-selection guarantee.")
    target = st.selectbox("Target variable", df.columns.tolist())
    task = "Regression" if pd.api.types.is_numeric_dtype(df[target]) and df[target].nunique()>10 else "Classification"
    st.info(f"Suggested task based on target type: {task}")
    model_name = st.selectbox("Model", ["Random Forest", "Linear / Logistic"])
    test_size = st.slider("Test set proportion", .1, .4, .2, .05)
    if st.button("Train model", type="primary"):
        work = df.dropna(subset=[target]).copy()
        X = work.drop(columns=[target])
        y = work[target]
        if X.shape[1] == 0:
            st.error("Add at least one predictor column.")
        elif y.nunique() < 2:
            st.error("The target needs at least two distinct values.")
        else:
            cat_cols = X.select_dtypes(exclude=np.number).columns.tolist()
            num_cols = X.select_dtypes(include=np.number).columns.tolist()
            transformers = []
            if num_cols:
                transformers.append(("num", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), num_cols))
            if cat_cols:
                transformers.append(("cat", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore"))]), cat_cols))
            prep = ColumnTransformer(transformers)
            is_reg = pd.api.types.is_numeric_dtype(y) and y.nunique()>10
            strat = y if (not is_reg and y.value_counts().min() >= 2) else None
            try:
                Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_size, random_state=42, stratify=strat)
                if is_reg:
                    estimator = RandomForestRegressor(n_estimators=200, random_state=42) if model_name=="Random Forest" else LinearRegression()
                else:
                    estimator = RandomForestClassifier(n_estimators=200, random_state=42) if model_name=="Random Forest" else LogisticRegression(max_iter=2000)
                pipe = Pipeline([("preprocess", prep), ("model", estimator)])
                pipe.fit(Xtr, ytr)
                pred = pipe.predict(Xte)
                st.subheader("Evaluation")
                if is_reg:
                    c1,c2 = st.columns(2)
                    c1.metric("R²", f"{r2_score(yte,pred):.4f}")
                    c2.metric("RMSE", f"{np.sqrt(mean_squared_error(yte,pred)):.4f}")
                    st.plotly_chart(px.scatter(x=yte, y=pred, labels={"x":"Observed","y":"Predicted"}, title="Observed vs predicted"), use_container_width=True)
                else:
                    st.metric("Accuracy", f"{accuracy_score(yte,pred):.4f}")
                    st.text(classification_report(yte,pred, zero_division=0))
                st.success("Model trained and evaluated on a held-out test set.")
            except Exception as e:
                st.error(f"Training could not be completed: {e}")

elif page == "Export":
    st.title("Export centre")
    require_data()
    st.write("Download the dataset or a basic data profile.")
    st.download_button("Download current dataset as CSV", df.to_csv(index=False).encode("utf-8"), "axiom_dataset.csv", "text/csv")
    profile = pd.DataFrame({"dtype":df.dtypes.astype(str), "missing":df.isna().sum(), "unique":df.nunique()})
    st.download_button("Download data profile as CSV", profile.to_csv().encode("utf-8"), "axiom_data_profile.csv", "text/csv")
    st.info("PDF research reports, workflow persistence, causal discovery and AI-assisted method selection are planned for later releases.")

st.divider()
st.caption("AXIOM 0.1 · Research prototype · Validate analytical assumptions and results before making consequential decisions.")
