from tbsf.ingest import extract_arxiv_id, extract_urls


def test_extract_arxiv_id_from_pdf():
    assert extract_arxiv_id("https://arxiv.org/pdf/2604.20994v1") == "2604.20994"


def test_extract_urls_multiline():
    text = "https://arxiv.org/abs/2604.02574\nhttps://arxiv.org/pdf/2604.03121v1"
    assert len(extract_urls(text)) == 2
