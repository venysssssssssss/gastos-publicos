use arrow::array::{Array, AsArray};
use arrow::datatypes::{DataType, Date32Type, Decimal128Type};
use bytes::Bytes;
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;

#[test]
fn latin1_com_acentos_negativo_e_vazio() {
    let csv = std::fs::read("tests/fixtures/amostra_latin1.csv").unwrap();
    let mut parquet = Vec::new();
    assert_eq!(normalizer::normalizar(&csv[..], &mut parquet).unwrap(), 3);

    let lote = ParquetRecordBatchReaderBuilder::try_new(Bytes::from(parquet))
        .unwrap()
        .build()
        .unwrap()
        .next()
        .unwrap()
        .unwrap();
    let schema = lote.schema();
    assert_eq!(schema.field(1).name(), "NOME MUNICÍPIO");
    assert_eq!(schema.field(2).data_type(), &DataType::Date32);
    assert_eq!(schema.field(3).data_type(), &DataType::Decimal128(18, 2));

    let nomes = lote.column(1).as_string::<i32>();
    assert_eq!(nomes.value(0), "VITÓRIA DA CONQUISTA");
    assert!(nomes.is_null(2));

    let valores = lote.column(3).as_primitive::<Decimal128Type>();
    assert_eq!(valores.value(0), 123456);
    assert_eq!(valores.value(1), -1050);
    assert!(valores.is_null(2));

    let datas = lote.column(2).as_primitive::<Date32Type>();
    assert_eq!(datas.value(0), 20103); // 15/01/2025
    assert!(datas.is_null(1));
}

#[test]
fn utf8_tambem_funciona() {
    let csv = "\"NOME\";\"VALOR\"\n\"SÃO FÉLIX\";\"1,00\"\n";
    let mut parquet = Vec::new();
    normalizer::normalizar(csv.as_bytes(), &mut parquet).unwrap();
    let lote = ParquetRecordBatchReaderBuilder::try_new(Bytes::from(parquet))
        .unwrap()
        .build()
        .unwrap()
        .next()
        .unwrap()
        .unwrap();
    assert_eq!(lote.column(0).as_string::<i32>().value(0), "SÃO FÉLIX");
}

#[test]
fn valor_invalido_falha_com_linha() {
    let csv = "\"NOME\";\"VALOR\"\n\"A\";\"1,00\"\n\"B\";\"Sem informação\"\n";
    let erro = normalizer::normalizar(csv.as_bytes(), Vec::new()).unwrap_err();
    assert!(format!("{erro:#}").contains("linha 3"), "{erro:#}");
}
