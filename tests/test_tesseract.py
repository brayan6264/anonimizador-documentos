from anonimizar.lectura.tesseract import boxes

TSV = """level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext
1\t1\t0\t0\t0\t0\t0\t0\t200\t100\t-1\t
5\t1\t1\t1\t1\t1\t20\t10\t40\t20\t91\tCelular
5\t1\t1\t1\t1\t2\t70\t10\t50\t20\t12\t3111111111
5\t1\t1\t1\t1\t3\t130\t10\t5\t20\t95\t """


def test_reads_each_word_with_its_place_as_a_fraction_of_the_page():
    assert boxes(TSV) == "0.1 0.1 0.3 0.3\tCelular\n0.35 0.1 0.6 0.3\t3111111111\n"
