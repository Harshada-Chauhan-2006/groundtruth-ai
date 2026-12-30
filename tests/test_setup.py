from verify_setup import make_and_read_pdf


def test_pdf_round_trip():
    assert make_and_read_pdf("hello") == "hello"
