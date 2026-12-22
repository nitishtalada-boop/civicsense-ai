from app.services.preprocessing import build_embedding_input, preprocess_text


def test_preprocessing_normalizes_typos_and_abbrevs():
    raw = "URGENT!! Huge pothle on 100ft rd opp hosp, waterrr leekage!!!"
    cleaned = preprocess_text(raw)
    assert "pothole" in cleaned
    assert "road" in cleaned
    assert "opposite" in cleaned
    assert "hospital" in cleaned
    assert "leakage" in cleaned
    assert "!!" not in cleaned
    assert cleaned == cleaned.lower()


def test_build_embedding_input_combines_title_and_desc():
    out = build_embedding_input("Broken streeetlight", "Lamp nt wrkng nr jn")
    assert "streetlight" in out
    assert "not working" in out
    assert "junction" in out
