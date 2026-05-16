from nps_platform.inference.question_rules import infer_question_profile


def test_infers_overall_recommend_score():
    profile = infer_question_profile("综合您的整体体验，您有多大可能推荐阿维塔？", [0, 7, 8, 9, 10])
    assert profile.module == "总体"
    assert profile.question_type == "score"
    assert profile.is_score is True
    assert profile.display_name == "总体体验评分"


def test_infers_endurance_open_text():
    profile = infer_question_profile("您认为“续航补能”哪些方面让您不满意？", ["续航短", "充电慢"])
    assert profile.module == "产品体验"
    assert profile.question_type == "open_text"
    assert profile.is_open_text is True
    assert profile.display_name == "续航补能不满意原因"


def test_infers_overall_recommend_reason_as_open_text():
    profile = infer_question_profile("请填写您给出该分数的原因：", ["销售讲解细致", "产品体验好"])
    assert profile.question_type == "open_text"
    assert profile.is_open_text is True
    assert profile.display_name == "总体推荐原因"


def test_infers_endurance_judgement_basis_as_choice():
    profile = infer_question_profile("针对“续航补能”，您是基于下面的哪些内容做出上述判断", ["续航达成率", "补能便利性"])
    assert profile.module == "产品体验"
    assert profile.question_type == "choice"
    assert profile.display_name == "续航补能判断依据"


def test_infers_real_overall_improvement_column_as_choice():
    profile = infer_question_profile(
        "您认为阿维塔哪些方面提升后会增加您的推荐意愿？",
        ["产品体验", "销售服务"],
    )
    assert profile.question_type == "choice"
    assert profile.display_name == "总体改进方向"


def test_infers_real_product_experience_improvement_column_as_choice():
    profile = infer_question_profile(
        "您认为【产品体验】哪些方面提升后会增加您的推荐意愿？",
        ["续航补能", "辅助驾驶"],
    )
    assert profile.question_type == "choice"
    assert profile.display_name == "产品体验改进方向"


def test_infers_score_from_integer_like_sample_values_only():
    integer_profile = infer_question_profile("任意评分", [None, "", "1", 2.0, 10])
    decimal_profile = infer_question_profile("任意评分", [1.5])

    assert integer_profile.question_type == "score"
    assert integer_profile.is_score is True
    assert decimal_profile.question_type != "score"
    assert decimal_profile.is_score is False


def test_open_text_column_takes_priority_over_numeric_string_samples():
    profile = infer_question_profile("请填写您给出该分数的原因：", ["1", "2", "10"])
    assert profile.question_type == "open_text"
    assert profile.is_open_text is True
    assert profile.is_score is False
