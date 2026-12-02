"""Machine-learning knowledge module (tabular supervised learning): Experta rules.

Output is a shortlist of candidate *pipelines* to evaluate. Where a
preprocessing step makes a model eligible, the pipeline step is attached to
the candidate rather than recommending the bare model.
"""

from __future__ import annotations

from app.engine.base import UNKNOWN, ConsultationEngine
from app.engine.compat import MATCH, TEST, P
from app.engine.facts import Answer, Candidate, Derived, Prop
from app.engine.registry import rule

NUM = P(lambda v: isinstance(v, (int, float)) and not isinstance(v, bool))
H = ("ALGORHYTHM-HEURISTIC",)
HAS_MISSING = P(lambda v: v in ("some", "extensive"))
HAS_CATEGORICAL = P(lambda v: v in ("categorical", "mixed"))
NOT_TABULAR = P(lambda v: v in ("text", "images", "audio", "mixed"))


def has(step: str) -> P:
    return P(lambda v: isinstance(v, tuple) and step in v)


def lacks(step: str) -> P:
    return P(lambda v: isinstance(v, tuple) and step not in v)


def lacks_or_unknown(step: str) -> P:
    return P(lambda v: v == UNKNOWN or (isinstance(v, tuple) and step not in v))


class MachineLearningEngine(ConsultationEngine):
    category = "machine_learning"

    # ------------------------------------------------------------ questions
    @rule(
        "ML-Q01", "question",
        conditions="A machine-learning consultation has started.",
        conclusion="Ask for the prediction task.",
        explanation="Predicting a group and predicting an amount need different models.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def q_task(self) -> None:
        self.ask("ml_task")

    @rule(
        "ML-Q02", "question",
        Answer(q="ml_task", v="unsure"),
        conditions="The user is unsure of the task type.",
        conclusion="Ask what the target column contains.",
        explanation="What is in that column tells us which kind of prediction this is.",
        status="sourced", sources=("ISLR2",),
    )
    def q_target_kind(self) -> None:
        self.ask("ml_target_kind")

    @rule(
        "ML-Q03", "question",
        Answer(q="ml_task", v=P(lambda v: v != "forecast")),
        conditions="The task question has been answered.",
        conclusion="Ask about data, features, preprocessing and constraints.",
        explanation="Machine-learning requirements",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def q_data(self) -> None:
        self.ask("ml_modality", reason="This module covers tables only; text, images and sound need different methods.")
        self.ask("ml_labels", reason="The models here learn from past examples where the right answer is known.")
        self.ask("ml_rows", reason="Some models become very slow with many rows, and small datasets need simpler models.")

    @rule(
        "ML-Q06", "question",
        Answer(q="ml_task"),
        Answer(q="ml_modality", v=P(lambda v: v in ("tabular", UNKNOWN))),
        conditions="The data is a table (or the user is not sure).",
        conclusion="Ask about the table's columns and explanation needs.",
        explanation="Table details",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def q_table(self) -> None:
        self.ask("ml_features", reason="With many columns and few rows, some models just memorise the data instead of learning.")
        self.ask("ml_feature_types", reason="Most models only accept numbers, so categories must be converted first.")
        self.ask("ml_missing", reason="Several models cannot handle empty cells unless they are filled in first.")
        self.ask("ml_interpret", reason="Some models are easy to read and explain; others are 'black boxes'.")

    @rule(
        "ML-Q07", "question",
        Answer(q="ml_task", v="forecast"),
        conditions="The user wants to forecast future values.",
        conclusion="Ask about the time series.",
        explanation="Time series",
        status="sourced", sources=("HYNDMAN-FPP3",),
    )
    def q_series(self) -> None:
        self.ask("ml_ts_history", reason="Simple methods work with short histories; learned models need much more.")
        self.ask("ml_ts_seasonal", reason="Repeating patterns need a method that models seasonality.")
        self.ask("ml_ts_series", reason="Many related series favour one model learned across all of them.")
        self.ask("ml_ts_external", reason="Only some methods can use outside factors such as promotions or holidays.")

    @rule(
        "ML-Q04", "question",
        Derived(name="task", value="classification"),
        conditions="The task is classification.",
        conclusion="Ask about class balance.",
        explanation="When one outcome is rare, accuracy alone is misleading, so models must be checked differently.",
        status="sourced", sources=("SKL-METRICS",),
    )
    def q_imbalance(self) -> None:
        self.ask("ml_imbalance")

    @rule(
        "ML-Q05", "question",
        Answer(q="ml_interpret", v=P(lambda v: v in ("essential", "preferred"))),
        conditions="Interpretability matters.",
        conclusion="Ask what kind of interpretability is meant.",
        explanation="Explaining the whole model and explaining single predictions lead to different choices.",
        status="sourced", sources=("ISLR2",),
    )
    def q_interpret_kind(self) -> None:
        self.ask("ml_interpret_kind")

    # ---------------------------------------------------------- derivations
    @rule(
        "ML-D01", "derivation",
        Answer(q="ml_task", v=MATCH.t & P(lambda v: v in ("classification", "regression", "forecast"))),
        conditions="Task stated directly.",
        conclusion="Derive the task.",
        explanation="Task taken from your answer.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def d_task(self, t: str) -> None:
        self.derive("task", t)

    @rule(
        "ML-D02", "derivation",
        Answer(q="ml_task", v="unsure"),
        Answer(q="ml_target_kind", v=MATCH.k & P(lambda v: v in ("category", "number"))),
        conditions="Task unsure, but the target's contents are known.",
        conclusion="Derive classification (categories) or regression (quantities).",
        explanation="Task inferred from the target column.",
        status="sourced", sources=("ISLR2",),
    )
    def d_task_from_target(self, k: str) -> None:
        self.derive("task", "classification" if k == "category" else "regression")

    @rule(
        "ML-D03", "derivation",
        Answer(q="ml_rows", v=MATCH.n & NUM),
        conditions="Row count known.",
        conclusion="Derive the row-count class.",
        explanation="Row count classified with documented thresholds.",
        sources=("SKL-ENSEMBLE",) + H,
    )
    def d_rows(self, n: float) -> None:
        h = self.module.h
        if n < h("rows_small_max"):
            self.derive("rows", "small")
        else:
            self.derive("rows_not_small", True)
            if n >= h("rows_large_min"):
                self.derive("rows", "large")
            elif n >= h("rows_medium_min"):
                self.derive("rows", "many")

    @rule(
        "ML-D04", "derivation",
        Answer(q="ml_rows", v=MATCH.n & NUM),
        Answer(q="ml_features", v=MATCH.p & NUM),
        TEST(lambda n, p: p >= n),
        conditions="At least as many features as rows.",
        conclusion="Derive wide_data.",
        explanation="With p >= n, unregularised least squares has no unique solution.",
        status="sourced", sources=("ISLR2",),
    )
    def d_wide(self) -> None:
        self.derive("wide_data", True)

    # ---------------------------------------------- scope and unsupported
    @rule(
        "ML-E00", "exclusion",
        Derived(name="task", value=MATCH.t),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="considered_for", value=MATCH.f),
        TEST(lambda t, f: t not in f),
        conditions="Candidate belongs to the other task.",
        conclusion="Remove it from the consultation scope.",
        explanation="{name} here is the variant for a different task.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def e_scope(self, c: str) -> None:
        self.exclude(c, scope=True)

    @rule(
        "ML-V01", "validation",
        Answer(q="ml_task", v="unsure"),
        Answer(q="ml_target_kind", v=UNKNOWN),
        conditions="Neither the task nor the target's contents are known.",
        conclusion="Report that the task cannot be determined.",
        explanation="It is not clear whether you are predicting a group or an amount, so a model that handles both is the safe start.",
        status="sourced", sources=("ISLR2", "SKL-ENSEMBLE"),
    )
    def v_task_unknown(self) -> None:
        self.unsupported(
            advice=(
                "Random Forest",
                "It works for predicting both groups and amounts, needs little tuning and is hard to get badly wrong, so it is a safe first model while you check your data.",
                "Look at the column you want to predict: names of groups means classification, measured amounts means regression; then ask again for a precise recommendation.",
                0.5,
            ),
            steps=(
                "Open the data and inspect the column you want to predict.",
                "If it holds labels from a fixed set, restart with 'A category'; if it holds measured quantities, choose 'A number'.",
            )
        )

    @rule(
        "ML-V02", "validation",
        Answer(q="ml_modality", v=MATCH.m & NOT_TABULAR),
        conditions="Input is not tabular.",
        conclusion="Report the modality as unsupported, with next steps.",
        explanation="The detailed rules cover tables only; {m} data needs a different kind of method.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def v_modality(self, m: str) -> None:
        steps = {
            "text": (
                "A common, well-documented starting point is to turn text into TF-IDF features and evaluate a linear model (logistic regression or a linear SVM) on them; this pipeline is not validated by this knowledge base.",
                "Transformer-based text models are another option; evaluate them with specialist guidance.",
            ),
            "images": ("Image tasks are usually handled with convolutional or pretrained vision models; seek specialist guidance.",),
            "audio": ("Audio tasks usually need feature extraction (for example spectrograms) or pretrained audio models; seek specialist guidance.",),
            "mixed": (
                "If you can reduce every input to fixed columns (numbers and categories), restart with 'Tabular'.",
                "Otherwise multi-modal modelling is needed, which is outside this module.",
            ),
        }[m]
        advice = {
            "text": (
                "TF-IDF + Logistic Regression",
                "Turns each text into word scores, then a simple linear model learns from them. Fast, reliable and easy to explain for most text tasks (use Ridge regression instead if you predict a number).",
                "For very large datasets or harder language tasks, fine-tune a pre-trained transformer such as DistilBERT.",
                0.7,
            ),
            "images": (
                "Transfer learning with a pre-trained CNN",
                "Start from a network already trained on millions of photos (for example ResNet or EfficientNet) and fine-tune it on your images. It works well even with a few hundred labelled images.",
                "With very little data, use the pre-trained network as a fixed feature extractor and train a logistic regression on top.",
                0.75,
            ),
            "audio": (
                "Spectrograms with a pre-trained audio network",
                "Turn each recording into a spectrogram (a picture of its sound) and fine-tune a network already trained on audio, such as YAMNet.",
                "For simple tasks, summary features such as MFCCs with a random forest can be enough.",
                0.6,
            ),
            "mixed": (
                "Convert everything to table columns, then Random Forest",
                "Reduce each input to numbers and categories (for example word counts for text) so one table describes each example, then use a robust table model.",
                "If that loses too much information, multi-modal deep learning is needed, which is outside this module.",
                0.5,
            ),
        }[m]
        self.unsupported(steps=steps, advice=advice, m=m)

    @rule(
        "ML-V03", "validation",
        Answer(q="ml_labels", v="unavailable"),
        conditions="No labels.",
        conclusion="Report that supervised learning cannot proceed.",
        explanation="Without labels the supported supervised workflow cannot proceed: there is nothing to learn the target from.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def v_no_labels(self) -> None:
        self.unsupported(
            advice=(
                "K-Means clustering",
                "Without recorded answers the computer cannot learn to predict, but it can group similar rows together. K-Means is simple, fast and a good first step.",
                "If the groups have unusual shapes or there are many outliers, try DBSCAN; to label data for prediction later, label a sample of rows.",
                0.5,
            ),
            steps=(
                "Label a representative sample of rows, then return to this consultation.",
                "If you want to discover structure rather than predict a target, unsupervised methods such as clustering apply; they are outside this module.",
            )
        )

    @rule(
        "ML-X13", "explanation",
        Answer(q="ml_labels", v="partial"),
        Candidate(id=MATCH.c),
        conditions="Labels for only some rows.",
        conclusion="Train and evaluate on the labelled rows; mention semi-supervised options for the rest.",
        explanation=(
            "Only some rows have the answer recorded, so the recommendation assumes you train and test on those rows only. "
            "Recording the answer for more rows is usually the most reliable way to get better results."
        ),
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def x_partial_labels(self, c: str) -> None:
        self.pipeline(c, 0, "Use only the rows where the answer is recorded.")
        self.note()

    @rule(
        "ML-C01", "condition",
        Answer(q="ml_modality", v=UNKNOWN),
        Candidate(id=MATCH.c),
        conditions="Data modality unknown.",
        conclusion="Every candidate is conditional on tabular data.",
        explanation="{name} is recommended here only for tabular data.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def c_modality(self, c: str) -> None:
        self.condition(c, "ml_modality")

    @rule(
        "ML-C02", "condition",
        Answer(q="ml_labels", v=UNKNOWN),
        Candidate(id=MATCH.c),
        conditions="Label availability unknown.",
        conclusion="Every candidate is conditional on labelled data.",
        explanation="{name} is a supervised method and needs labelled training rows.",
        status="sourced", sources=("SKL-SUPERVISED",),
    )
    def c_labels(self, c: str) -> None:
        self.condition(c, "ml_labels")

    # ------------------------------------------------------- missing values
    @rule(
        "ML-E01", "exclusion",
        Answer(q="ml_missing", v=HAS_MISSING),
        Answer(q="ml_preprocessing", v=lacks("impute")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_missing", value=False),
        conditions="Missing values AND no imputation step AND candidate cannot accept missing values.",
        conclusion="Exclude the candidate.",
        explanation="{name} cannot work with empty cells, and you cannot fill them in.",
        status="sourced", sources=("SKL-IMPUTE",),
    )
    def e_missing(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "ML-C03", "condition",
        Answer(q="ml_missing", v=HAS_MISSING),
        Answer(q="ml_preprocessing", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_missing", value=False),
        conditions="Missing values AND unknown whether imputation is possible.",
        conclusion="Candidate is conditional on an imputation step.",
        explanation="{name} needs the empty cells filled in first.",
        status="sourced", sources=("SKL-IMPUTE",),
    )
    def c_missing_preprocess(self, c: str) -> None:
        self.condition(c, "ml_preprocessing")

    @rule(
        "ML-C04", "condition",
        Answer(q="ml_missing", v=UNKNOWN),
        Answer(q="ml_preprocessing", v=lacks_or_unknown("impute")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_missing", value=False),
        conditions="Unknown whether values are missing AND no confirmed imputation step.",
        conclusion="Candidate is conditional on there being no missing values.",
        explanation="{name} cannot handle empty cells unless they are filled in first.",
        status="sourced", sources=("SKL-IMPUTE",),
    )
    def c_missing_unknown(self, c: str) -> None:
        self.condition(c, "ml_missing")

    @rule(
        "ML-X01", "explanation",
        Answer(q="ml_missing", v=P(lambda v: v in ("some", "extensive", UNKNOWN))),
        Answer(q="ml_preprocessing", v=has("impute")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_missing", value=False),
        conditions="Missing values possible AND imputation available, for models that need it.",
        conclusion="Add an imputation pipeline step.",
        explanation="Pipeline",
        status="sourced", sources=("SKL-IMPUTE",),
    )
    def x_impute(self, c: str) -> None:
        self.pipeline(c, 1, "Fill in the empty cells (for example with the column average).")

    @rule(
        "ML-X02", "explanation",
        Answer(q="ml_missing", v="extensive"),
        conditions="Many missing values.",
        conclusion="Add a general note on missingness.",
        explanation="With many empty cells, check whether a cell being empty means something, and how filling them in changes the data.",
        status="sourced", sources=("SKL-IMPUTE",),
    )
    def x_extensive_missing(self) -> None:
        self.note()

    # ---------------------------------------------------------- categorical
    @rule(
        "ML-E02", "exclusion",
        Answer(q="ml_feature_types", v=HAS_CATEGORICAL),
        Answer(q="ml_preprocessing", v=lacks("encode")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_categorical", value=False),
        conditions="Categorical features AND no encoding step AND candidate needs numeric input.",
        conclusion="Exclude the candidate.",
        explanation="{name} needs categories turned into numbers, and you cannot do that step.",
        status="sourced", sources=("SKL-PREPROC",),
    )
    def e_categorical(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "ML-C05", "condition",
        Answer(q="ml_feature_types", v=HAS_CATEGORICAL),
        Answer(q="ml_preprocessing", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_categorical", value=False),
        conditions="Categorical features AND unknown whether encoding is possible.",
        conclusion="Candidate is conditional on an encoding step.",
        explanation="{name} needs an encoding step for your categorical features.",
        status="sourced", sources=("SKL-PREPROC",),
    )
    def c_categorical_preprocess(self, c: str) -> None:
        self.condition(c, "ml_preprocessing")

    @rule(
        "ML-C06", "condition",
        Answer(q="ml_feature_types", v=UNKNOWN),
        Answer(q="ml_preprocessing", v=lacks_or_unknown("encode")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_categorical", value=False),
        conditions="Feature types unknown AND no confirmed encoding step.",
        conclusion="Candidate is conditional on numerical features.",
        explanation="{name} accepts categorical features only after encoding.",
        status="sourced", sources=("SKL-PREPROC",),
    )
    def c_types_unknown(self, c: str) -> None:
        self.condition(c, "ml_feature_types")

    @rule(
        "ML-X03", "explanation",
        Answer(q="ml_feature_types", v=P(lambda v: v in ("categorical", "mixed", UNKNOWN))),
        Answer(q="ml_preprocessing", v=has("encode")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_categorical", value=False),
        conditions="Categorical features possible AND encoding available, for models that need it.",
        conclusion="Add an encoding pipeline step.",
        explanation="Pipeline",
        status="sourced", sources=("SKL-PREPROC",),
    )
    def x_encode(self, c: str) -> None:
        self.pipeline(c, 2, "Turn categories into numbers (for example one column per category).")

    @rule(
        "ML-X04", "explanation",
        Answer(q="ml_feature_types", v=HAS_CATEGORICAL),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="native_categorical", value=True),
        conditions="Categorical features, for a model with native categorical support.",
        conclusion="Add an implementation note.",
        explanation="Declare your categorical columns (the categorical_features parameter) so {name} handles them natively.",
        status="sourced", sources=("SKL-ENSEMBLE",),
    )
    def x_native_categorical(self, c: str) -> None:
        self.note(c)

    @rule(
        "ML-E03", "exclusion",
        Answer(q="ml_feature_types", v=HAS_CATEGORICAL),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="numerical_only", value=True),
        conditions="Categorical features, for a numerical-only variant.",
        conclusion="Exclude the candidate.",
        explanation="{name} models each feature as a per-class Gaussian, which does not fit categorical features (other Naive Bayes variants are not modelled here).",
        status="sourced", sources=("SKL-NB",),
    )
    def e_gaussian_nb(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "ML-C07", "condition",
        Answer(q="ml_feature_types", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="numerical_only", value=True),
        conditions="Feature types unknown, for a numerical-only variant.",
        conclusion="Candidate is conditional on numerical features.",
        explanation="{name} applies only to numerical features.",
        status="sourced", sources=("SKL-NB",),
    )
    def c_gaussian_nb(self, c: str) -> None:
        self.condition(c, "ml_feature_types")

    # -------------------------------------------------------------- scaling
    @rule(
        "ML-X05", "explanation",
        Answer(q="ml_preprocessing", v=has("scale")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="needs_scaling", value=True),
        conditions="Scaling available, for scale-sensitive models.",
        conclusion="Add a scaling pipeline step.",
        explanation="Pipeline",
        status="sourced", sources=("SKL-PREPROC", "SKL-SVM"),
    )
    def x_scale(self, c: str) -> None:
        self.pipeline(c, 3, "Standardise numerical features (StandardScaler).")

    @rule(
        "ML-S13", "suitability",
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="everyday_default", value=MATCH.s),
        conditions="Always; candidate has an everyday-default rating.",
        conclusion="Give dependable general-purpose choices a small head start.",
        explanation="{name} is a dependable everyday choice.",
        weight=0.35, dim="everyday", sources=H,
    )
    def s_everyday_default(self, c: str, s: float) -> None:
        # Small weight in its own dimension: it only decides when your answers do not.
        self.support(c, factor=s)

    @rule(
        "ML-S20", "suitability",
        Answer(q="ml_feature_types", v=HAS_CATEGORICAL),
        Derived(name="task", value=P(lambda t: t in ("classification", "regression"))),
        Candidate(id=MATCH.c & P(lambda c: c in ("ml_clf_cat", "ml_reg_cat"))),
        conditions="Category columns present, for CatBoost.",
        conclusion="Support CatBoost.",
        explanation="You have category columns: CatBoost was designed to handle them directly, without manual encoding.",
        weight=0.4, dim="categorical", sources=("CATBOOST2018",) + H,
    )
    def s_catboost_categories(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S21", "suitability",
        Derived(name="rows", value="large"),
        Candidate(id=MATCH.c & P(lambda c: c in ("ml_clf_lgbm", "ml_reg_lgbm"))),
        conditions="Very large dataset, for LightGBM.",
        conclusion="Support LightGBM.",
        explanation="Your dataset is very large: LightGBM is built for training speed on large data.",
        weight=0.55, dim="speed_large", sources=("LIGHTGBM2017",) + H,
    )
    def s_lightgbm_large(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S22", "suitability",
        Derived(name="rows", value="small"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="boosting_library", value=MATCH.lib),
        conditions="Small dataset, for boosting libraries.",
        conclusion="Weigh against heavily tuned boosting on small data.",
        explanation="Your dataset is small: {name} has many settings and can easily memorise the data instead of learning from it.",
        weight=-0.3, dim="small_data", sources=("LIGHTGBM2017",) + H,
    )
    def s_boosting_small(self, c: str, lib: str) -> None:
        self.support(c)

    @rule(
        "ML-S30", "suitability",
        Answer(q="ml_ts_history", v=MATCH.n & NUM & P(lambda n: n < 50)),
        Candidate(id=MATCH.c & P(lambda c: c in ("ts_ets", "ts_arima", "ts_lgbm_lags"))),
        conditions="Short history (under 50 time points).",
        conclusion="Favour simple methods; weigh against learned models.",
        explanation="With a short history, {verdict}.",
        weight=0.6, dim="history", sources=("HYNDMAN-FPP3",) + H,
    )
    def s_ts_short(self, c: str, n: float) -> None:
        verdict = {"ts_ets": (1.0, "exponential smoothing needs the least data"),
                   "ts_arima": (0.3, "ARIMA can work but has little to estimate from"),
                   "ts_lgbm_lags": (-1.0, "a machine-learning model has too little history to learn from")}[c]
        self.support(c, factor=verdict[0], verdict=verdict[1])

    @rule(
        "ML-S31", "suitability",
        Answer(q="ml_ts_seasonal", v="yes"),
        Candidate(id=MATCH.c & P(lambda c: c in ("ts_ets", "ts_arima", "ts_prophet"))),
        conditions="Seasonal pattern present.",
        conclusion="Support methods that model seasonality.",
        explanation="Your series repeats a pattern: {name} models seasonality directly.",
        weight=0.4, dim="seasonality", sources=("HYNDMAN-FPP3", "TAYLOR2018") + H,
    )
    def s_ts_seasonal(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S32", "suitability",
        Answer(q="ml_ts_series", v="many"),
        Candidate(id=MATCH.c & P(lambda c: c in ("ts_lgbm_lags", "ts_ets", "ts_arima"))),
        conditions="Many related series.",
        conclusion="Favour one global model over one model per series.",
        explanation="You forecast many related series: {verdict}.",
        weight=0.7, dim="series", sources=("M5-2022",) + H,
    )
    def s_ts_many(self, c: str) -> None:
        verdict = {"ts_lgbm_lags": (1.0, "one LightGBM model learns from all of them together, the approach that won a major international forecasting competition"),
                   "ts_ets": (-0.3, "exponential smoothing needs a separate model for each series"),
                   "ts_arima": (-0.3, "ARIMA needs a separate, tuned model for each series")}[c]
        self.support(c, factor=verdict[0], verdict=verdict[1])

    @rule(
        "ML-S33", "suitability",
        Answer(q="ml_ts_external", v="yes"),
        Candidate(id=MATCH.c & P(lambda c: c.startswith("ts_"))),
        conditions="Known outside factors.",
        conclusion="Favour methods that can use outside factors.",
        explanation="Outside factors are known in advance: {verdict}.",
        weight=0.5, dim="external", sources=("HYNDMAN-FPP3", "TAYLOR2018", "M5-2022") + H,
    )
    def s_ts_external(self, c: str) -> None:
        verdict = {"ts_lgbm_lags": (1.0, "LightGBM uses them as ordinary input columns"),
                   "ts_prophet": (0.8, "Prophet adds holidays and extra factors directly"),
                   "ts_arima": (0.4, "ARIMA can include them (ARIMAX)"),
                   "ts_ets": (-1.0, "exponential smoothing cannot use them")}[c]
        self.support(c, factor=verdict[0], verdict=verdict[1])

    @rule(
        "ML-X20", "explanation",
        Answer(q="ml_task", v="forecast"),
        conditions="Forecasting task.",
        conclusion="Add evaluation advice for forecasts.",
        explanation="Check any method against a seasonal naive forecast (repeat the last season), and test on the most recent period rather than random rows.",
        status="sourced", sources=("HYNDMAN-FPP3",),
    )
    def x_forecast_eval(self) -> None:
        self.note()

    @rule(
        "ML-S23", "suitability",
        Derived(name="rows", value="small"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="neural", value=True),
        conditions="Small dataset, for a neural network.",
        conclusion="Weigh against the neural network.",
        explanation="Your dataset is small: a neural network has a lot to learn and is likely to memorise the data instead of learning from it.",
        weight=-0.5, dim="small_data", sources=("SKL-NEURAL", "ISLR2") + H,
    )
    def s_mlp_small(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S24", "suitability",
        Answer(q="ml_modality", v="tabular"),
        Derived(name="rows_not_small", value=True),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="neural", value=True),
        conditions="Medium or large table, for a neural network.",
        conclusion="Weigh slightly against the neural network.",
        explanation="On tables, tree-based models are usually just as accurate as a neural network, with much less tuning.",
        weight=-0.3, dim="tabular", sources=("GRINSZTAJN2022",) + H, gates=("ml_modality",),
    )
    def s_mlp_tabular(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S01", "suitability",
        Answer(q="ml_preprocessing", v=lacks("scale")),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="needs_scaling", value=True),
        conditions="No scaling step, for scale-sensitive models.",
        conclusion="Weigh against the candidate.",
        explanation="{name} needs numbers rescaled to similar ranges, and you cannot do that step.",
        weight=-0.6, dim="scaling", sources=("SKL-PREPROC", "SKL-SVM") + H,
    )
    def s_no_scaling(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-X06", "explanation",
        Answer(q="ml_preprocessing", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="needs_scaling", value=True),
        conditions="Unknown preprocessing, for scale-sensitive models.",
        conclusion="Add a scaling reminder.",
        explanation="{name} should be preceded by feature scaling (StandardScaler).",
        status="sourced", sources=("SKL-PREPROC",),
    )
    def x_scale_reminder(self, c: str) -> None:
        self.note(c)

    # ------------------------------------------------------ interpretability
    @rule(
        "ML-E04", "exclusion",
        Answer(q="ml_interpret", v="essential"),
        Answer(q="ml_interpret_kind", v="global"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="intrinsic_global", value=False),
        conditions="A readable global model is essential AND candidate is not intrinsically interpretable.",
        conclusion="Exclude the candidate.",
        explanation="You need to read how the whole model decides, and {name} cannot be read directly.",
        status="sourced", sources=("ISLR2",),
    )
    def e_interpret(self, c: str) -> None:
        self.exclude(c)

    @rule(
        "ML-C08", "condition",
        Answer(q="ml_interpret", v="essential"),
        Answer(q="ml_interpret_kind", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="intrinsic_global", value=False),
        conditions="Interpretability essential, kind unknown, model not intrinsically interpretable.",
        conclusion="Candidate is conditional on per-prediction explanations being enough.",
        explanation="{name} fits only if explaining each prediction afterwards (rather than reading the model) is enough for you.",
        status="sourced", sources=("ISLR2",),
    )
    def c_interpret_kind(self, c: str) -> None:
        self.condition(c, "ml_interpret_kind")

    @rule(
        "ML-C09", "condition",
        Answer(q="ml_interpret", v=UNKNOWN),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="intrinsic_global", value=False),
        conditions="Unknown whether interpretability is essential, for opaque models.",
        conclusion="Candidate is conditional on interpretability not being essential.",
        explanation="{name} is opaque, so it fits only if a directly readable model is not essential.",
        status="sourced", sources=("ISLR2",),
    )
    def c_interpret(self, c: str) -> None:
        self.condition(c, "ml_interpret")

    @rule(
        "ML-X07", "explanation",
        Answer(q="ml_interpret", v="essential"),
        Answer(q="ml_interpret_kind", v="local"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="intrinsic_global", value=False),
        conditions="Per-prediction explanations essential, for opaque models.",
        conclusion="Add a note on post-hoc explanation.",
        explanation="To explain single predictions from {name}, use an explanation tool (for example SHAP) and check that the explanations are consistent.",
        status="sourced", sources=("ISLR2",),
    )
    def x_post_hoc(self, c: str) -> None:
        self.note(c)

    @rule(
        "ML-S02", "suitability",
        Answer(q="ml_interpret", v=P(lambda v: v in ("essential", "preferred"))),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="interpretability", value=MATCH.r),
        conditions="Interpretability matters; candidate has an interpretability rating.",
        conclusion="Adjust support by the rating.",
        explanation="Interpretability matters to you; {name} has an interpretability rating of {r:+.1f}.",
        weight=0.8, dim="interpretability", sources=("ISLR2",) + H,
    )
    def s_interpret(self, c: str, r: float) -> None:
        # When post-hoc, per-prediction explanations are acceptable, opacity is not held against a model.
        if r < 0 and self.answer("ml_interpret_kind") == "local":
            return
        # A stated preference counts for 60% of an essential requirement.
        strength = 1.0 if self.answer("ml_interpret") == "essential" else 0.6
        self.support(c, factor=r * strength, r=r)

    @rule(
        "ML-X08", "explanation",
        Answer(q="ml_interpret", v=P(lambda v: v in ("essential", "preferred"))),
        Candidate(id=MATCH.c & P(lambda c: c.endswith("_tree"))),
        conditions="Interpretability matters, for a decision tree.",
        conclusion="Add a depth note.",
        explanation="Keep the tree shallow (for example a maximum depth of 3 to 5) so it stays readable.",
        status="sourced", sources=("SKL-TREE",),
    )
    def x_tree_depth(self, c: str) -> None:
        self.note(c)

    # ------------------------------------------------------------ data scale
    @rule(
        "ML-S03", "suitability",
        Derived(name="rows", value=MATCH.size & P(lambda v: v in ("many", "large"))),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="kernel", value=True),
        conditions="Many rows, for kernel SVM/SVR.",
        conclusion="Weigh against kernel methods (strongly when rows are large).",
        explanation="{name} gets much slower to train as rows increase, which is costly with this many rows.",
        weight=-0.8, dim="scale", sources=("SKL-SVM",) + H,
    )
    def s_kernel_rows(self, size: str, c: str) -> None:
        self.support(c, factor=1.0 if size == "large" else 0.5)

    @rule(
        "ML-S04", "suitability",
        Derived(name="rows", value=P(lambda v: v in ("many", "large"))),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="large_data", value=True),
        conditions="Many rows, for histogram-based gradient boosting.",
        conclusion="Support the candidate.",
        explanation="scikit-learn documents its histogram-based gradient boosting as much faster than classic gradient boosting once data reaches tens of thousands of rows.",
        weight=0.4, dim="scale", sources=("SKL-ENSEMBLE",) + H,
    )
    def s_large_data(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S05", "suitability",
        Derived(name="rows", value="small"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="simple_model", value=True),
        conditions="Few rows, for simple low-variance models.",
        conclusion="Support the candidate.",
        explanation="With few rows, a simple model such as {name} is less likely to memorise the data.",
        weight=0.3, dim="scale", sources=("ISLR2",) + H,
    )
    def s_small_data(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S06", "suitability",
        Derived(name="rows", value="large"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="instance_based", value=True),
        conditions="Very many rows, for k-NN.",
        conclusion="Weigh against k-NN.",
        explanation="{name} stores and searches the whole training set, which becomes expensive with this many rows.",
        weight=-0.4, dim="scale", sources=("SKL-NEIGHBORS",) + H,
    )
    def s_knn_rows(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S07", "suitability",
        Answer(q="ml_modality", v="tabular"),
        Derived(name="rows_not_small", value=True),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="tabular_ensemble", value=MATCH.r),
        conditions="Tabular data with at least ~1,000 rows, for tree ensembles.",
        conclusion="Support tree ensembles.",
        explanation="On tables of this size, tree-based models such as {name} are consistently among the most accurate.",
        weight=0.5, dim="tabular", sources=("GRINSZTAJN2022",) + H, gates=('ml_modality',),
    )
    def s_tabular_ensemble(self, c: str, r: float) -> None:
        self.support(c, factor=r)

    @rule(
        "ML-S08", "suitability",
        Derived(name="wide_data", value=True),
        Candidate(id=MATCH.c & P(lambda c: c in ("ml_reg_ridge", "ml_clf_logreg"))),
        conditions="At least as many features as rows, for regularised linear models.",
        conclusion="Support the candidate.",
        explanation="With at least as many features as rows, {name}'s L2 penalty keeps the fit stable.",
        weight=0.5, dim="shape", status="sourced", sources=("ISLR2", "SKL-LINEAR"),
    )
    def s_wide_regularised(self, c: str) -> None:
        self.support(c)

    @rule(
        "ML-S09", "suitability",
        Derived(name="wide_data", value=True),
        Candidate(id="ml_reg_linear"),
        conditions="At least as many features as rows, for OLS.",
        conclusion="Weigh strongly against OLS.",
        explanation="With as many columns as rows, plain linear regression cannot find a reliable answer.",
        weight=-0.7, dim="shape", status="sourced", sources=("ISLR2",),
    )
    def s_wide_ols(self) -> None:
        self.support("ml_reg_linear")

    # ---------------------------------------------------- budget and latency
    @rule(
        "ML-S10", "suitability",
        Answer(q="ml_budget", v="limited"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="training_cost", value=MATCH.cost & P(lambda v: v in ("low", "high"))),
        conditions="Limited training budget.",
        conclusion="Support cheap-to-train models; weigh against expensive ones.",
        explanation="Your training budget is limited and {name} is {verdict} to train.",
        weight=0.4, dim="budget", sources=("SKL-SVM", "SKL-LINEAR") + H,
    )
    def s_budget(self, c: str, cost: str) -> None:
        if cost == "low":
            self.support(c, verdict="cheap")
        else:
            self.support(c, factor=-1.25, verdict="expensive")

    @rule(
        "ML-S11", "suitability",
        Answer(q="ml_latency", v="low"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="fast_prediction", value=MATCH.fast),
        conditions="Low-latency single predictions needed.",
        conclusion="Support models that predict cheaply; weigh against those that do not.",
        explanation="You need quick single predictions; {name} {verdict}.",
        weight=0.3, dim="latency", sources=("SKL-PERF", "SKL-NEIGHBORS") + H,
    )
    def s_latency(self, c: str, fast: bool) -> None:
        if fast:
            self.support(c, verdict="predicts cheaply")
        else:
            self.support(c, factor=-1.5, verdict="has a comparatively expensive prediction step")

    @rule(
        "ML-S12", "suitability",
        Answer(q="ml_sparse", v="sparse"),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="sparse_friendly", value=MATCH.ok),
        conditions="Sparse features.",
        conclusion="Support linear models; weigh mildly against others.",
        explanation="Your features are sparse; {name} {verdict}.",
        weight=0.4, dim="sparse", sources=("SKL-LINEAR",) + H,
    )
    def s_sparse(self, c: str, ok: bool) -> None:
        if ok:
            self.support(c, verdict="is a standard strong baseline on sparse, high-dimensional data")
        else:
            self.support(c, factor=-0.5, verdict="is less suited to very sparse, high-dimensional inputs")

    # ------------------------------------------------------- general notes
    @rule(
        "ML-X09", "explanation",
        Answer(q="ml_imbalance", v="imbalanced"),
        conditions="Imbalanced classes.",
        conclusion="Add an evaluation note; do not change model support.",
        explanation="Because one outcome is rare, do not judge models by plain accuracy: use measures such as F1 score, and give the rare outcome more weight when training.",
        status="sourced", sources=("SKL-METRICS", "SKL-MODELSEL"),
    )
    def x_imbalance(self) -> None:
        self.note()

    @rule(
        "ML-X10", "explanation",
        Answer(q="ml_compute", v="gpu"),
        conditions="A GPU is available.",
        conclusion="State that GPU availability does not favour complex models.",
        explanation="A GPU does not make a more complex model more suitable. The scikit-learn estimators listed here train on the CPU; some gradient-boosting libraries can use a GPU, which matters only if training time becomes a bottleneck.",
        sources=H,
    )
    def x_gpu(self) -> None:
        self.note()

    @rule(
        "ML-X11", "explanation",
        Derived(name="task", value=MATCH.t),
        conditions="A supported task is established.",
        conclusion="State that the output is a shortlist to evaluate.",
        explanation="Try the recommended model and the alternatives on your own data and compare their results; no accuracy is promised in advance.",
        status="sourced", sources=("SKL-MODELSEL",),
    )
    def x_evaluate(self, t: str) -> None:
        self.note()

    @rule(
        "ML-X12", "explanation",
        Derived(name="task", value=MATCH.t),
        Candidate(id=MATCH.c),
        Prop(cand=MATCH.c, key="considered_for", value=MATCH.f),
        TEST(lambda t, f: t in f),
        conditions="Candidate in scope.",
        conclusion="Close each pipeline with a fit-and-evaluate step.",
        explanation="Pipeline",
        status="sourced", sources=("SKL-MODELSEL",),
    )
    def x_fit_step(self, t: str, c: str) -> None:
        self.pipeline(c, 9, f"Train {self.module.candidate(c).name}, then test it on data it has not seen and compare it with the alternatives.")
