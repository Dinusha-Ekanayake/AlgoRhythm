from app.services.recommendation import evaluate

from .conftest import cand, ids


def test_classification_and_regression_candidates_are_separate(ml_run) -> None:
    clf = ml_run()
    assert all(c["id"].startswith("ml_clf_") for c in clf["compatible"] + clf["conditional"] + clf["excluded"])
    reg = ml_run(ml_task="regression", ml_imbalance=None)
    assert all(c["id"].startswith("ml_reg_") for c in reg["compatible"] + reg["conditional"] + reg["excluded"])


def test_unsure_task_is_resolved_from_the_target_column() -> None:
    response = evaluate("machine_learning", {"ml_task": "unsure"})
    assert response["pending"][0] == "ml_target_kind"


def test_missing_labels_are_unsupported(ml_run) -> None:
    result = ml_run(ml_labels="unavailable")
    assert result["status"] == "unsupported"
    assert result["primary"] == []


def test_partial_labels_still_recommend_models_trained_on_labelled_rows(ml_run) -> None:
    full = ml_run()
    result = ml_run(ml_labels="partial")
    assert result["status"] not in ("unsupported", "no_candidate")
    assert result["primary"], "partly labelled data should still get recommendations"
    assert result["primary"] == full["primary"], "partial labels only add advice; they do not change the ranking"
    assert any("answer recorded" in n for n in result["general_notes"])
    leader = next(c for c in result["compatible"] if c["id"] == result["primary"][0])
    assert any("answer is recorded" in p["step"] for p in leader["pipeline"])


def test_unsupported_modality_is_routed_to_a_limitation() -> None:
    response = evaluate("machine_learning", {"ml_task": "classification", "ml_modality": "images"})
    assert response["complete"]
    assert response["result"]["status"] == "unsupported"


def test_text_gets_bounded_guidance_not_a_forced_recommendation() -> None:
    response = evaluate("machine_learning", {"ml_task": "classification", "ml_modality": "text"})
    steps = " ".join(response["result"]["unsupported"][0]["next_steps"])
    assert "TF-IDF" in steps and "not validated" in steps


def test_missing_values_without_imputation_exclude_models_that_need_it(ml_run) -> None:
    result = ml_run(ml_missing="some", ml_preprocessing=["scale"])
    assert cand(result, "ml_clf_logreg")["eligibility"] == "excluded"
    assert cand(result, "ml_clf_gbt")["eligibility"] == "compatible"


def test_imputation_makes_the_pipeline_eligible(ml_run) -> None:
    result = ml_run(ml_missing="some", ml_preprocessing=["impute", "scale"])
    logreg = cand(result, "ml_clf_logreg")
    assert logreg["eligibility"] == "compatible"
    steps = [p["step"] for p in logreg["pipeline"]]
    assert steps[0].startswith("Fill in the empty cells") and steps[-1].startswith("Train")


def test_categorical_features_without_encoding(ml_run) -> None:
    result = ml_run(ml_feature_types="mixed", ml_preprocessing=["scale"])
    assert cand(result, "ml_clf_logreg")["eligibility"] == "excluded"
    assert cand(result, "ml_clf_gbt")["eligibility"] == "compatible"  # native categorical support
    assert cand(result, "ml_clf_gnb")["eligibility"] == "excluded"  # numerical-only variant


def test_unknown_preprocessing_makes_dependent_models_conditional(ml_run) -> None:
    result = ml_run(ml_missing="some", ml_preprocessing="unknown")
    assert cand(result, "ml_clf_logreg")["eligibility"] == "conditional"


def test_essential_global_interpretability_excludes_opaque_models(ml_run) -> None:
    result = ml_run(ml_interpret="essential", ml_interpret_kind="global")
    excluded = set(ids(result["excluded"]))
    assert {"ml_clf_rf", "ml_clf_gbt", "ml_clf_svm", "ml_clf_knn"} <= excluded
    assert "ml_clf_logreg" in ids(result["compatible"])


def test_per_prediction_interpretability_keeps_ensembles_with_a_note(ml_run) -> None:
    result = ml_run(ml_interpret="essential", ml_interpret_kind="local")
    gbt = cand(result, "ml_clf_gbt")
    assert gbt["eligibility"] == "compatible"
    assert any("explanation tool" in n for n in gbt["notes"])


def test_large_data_and_limited_budget_weigh_against_kernel_svm(ml_run) -> None:
    result = ml_run(ml_rows=500000, ml_budget="limited")
    assert cand(result, "ml_clf_svm")["cf"] < 0


def test_low_latency_weighs_against_knn(ml_run) -> None:
    result = ml_run(ml_latency="low")
    assert cand(result, "ml_clf_knn")["cf"] < 0


def test_imbalance_does_not_change_model_support(ml_run) -> None:
    balanced = ml_run(ml_imbalance="balanced")
    imbalanced = ml_run(ml_imbalance="imbalanced")
    assert [(c["id"], c["cf"]) for c in balanced["compatible"]] == [(c["id"], c["cf"]) for c in imbalanced["compatible"]]
    assert any("F1 score" in n for n in imbalanced["general_notes"])


def test_gpu_does_not_favour_complex_models(ml_run) -> None:
    cpu = ml_run(ml_compute="cpu")
    gpu = ml_run(ml_compute="gpu")
    assert [(c["id"], c["cf"]) for c in cpu["compatible"]] == [(c["id"], c["cf"]) for c in gpu["compatible"]]


def test_more_features_than_rows_favours_ridge_over_ols(ml_run) -> None:
    result = ml_run(ml_task="regression", ml_imbalance=None, ml_rows=200, ml_features=500)
    assert cand(result, "ml_reg_ridge")["cf"] > cand(result, "ml_reg_linear")["cf"]
    assert cand(result, "ml_reg_linear")["cf"] < 0


def test_no_accuracy_is_promised(ml_run) -> None:
    result = ml_run()
    assert any("no accuracy is promised" in n for n in result["general_notes"])
    text = str(result).lower()
    assert "% accuracy" not in text and "guaranteed accuracy" not in text


def test_local_interpretability_does_not_penalise_opaque_models(ml_run) -> None:
    result = ml_run(ml_interpret="essential", ml_interpret_kind="local")
    gbt = cand(result, "ml_clf_gbt")
    assert all(r["dimension"] != "interpretability" for r in gbt["reasons_against"])
