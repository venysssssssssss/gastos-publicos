//! Normaliza CSVs do Portal da Transparência para Parquet.
//!
//! - Encoding: Latin-1/Windows-1252 (padrão do Portal) ou UTF-8, detectado pelos primeiros bytes.
//! - Separador `;`.
//! - Coluna cujo cabeçalho contém "VALOR" → Decimal(18,2), lendo `1.234,56` e `-1.234,56`.
//! - Coluna cujo cabeçalho contém "DATA" → Date, lendo `dd/mm/aaaa`.
//! - Demais colunas → texto. Campo vazio → nulo.
//!
//! Valor ou data fora do formato interrompe com o número da linha: falha alta, nunca silenciosa.

use std::io::{Read, Write};
use std::sync::Arc;

use anyhow::{Context, Result, bail};
use arrow::array::{ArrayRef, Date32Builder, Decimal128Builder, StringBuilder};
use arrow::datatypes::{DataType, Field, Schema};
use arrow::record_batch::RecordBatch;
use chrono::NaiveDate;
use encoding_rs::{UTF_8, WINDOWS_1252};
use encoding_rs_io::DecodeReaderBytesBuilder;
use parquet::arrow::ArrowWriter;
use parquet::basic::Compression;
use parquet::file::properties::WriterProperties;

const LOTE: usize = 64 * 1024;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Tipo {
    Texto,
    Valor,
    Data,
}

pub fn tipo_da_coluna(cabecalho: &str) -> Tipo {
    let c = cabecalho.to_uppercase();
    if c.contains("VALOR") {
        Tipo::Valor
    } else if c.contains("DATA") {
        Tipo::Data
    } else {
        Tipo::Texto
    }
}

/// `1.234,56` → 123456 (centavos). Aceita sinal e até duas casas decimais.
pub fn centavos(texto: &str) -> Result<i128> {
    let t = texto.trim();
    let (negativo, t) = match t.strip_prefix('-') {
        Some(resto) => (true, resto),
        None => (false, t),
    };
    let (inteiro, decimal) = t.split_once(',').unwrap_or((t, ""));
    let inteiro: String = inteiro.chars().filter(|&c| c != '.').collect();
    let valido = !inteiro.is_empty()
        && inteiro.chars().all(|c| c.is_ascii_digit())
        && decimal.len() <= 2
        && decimal.chars().all(|c| c.is_ascii_digit());
    if !valido {
        bail!("valor inválido: {texto:?}");
    }
    let v = inteiro.parse::<i128>()? * 100 + format!("{decimal:0<2}").parse::<i128>()?;
    Ok(if negativo { -v } else { v })
}

/// `dd/mm/aaaa` → dias desde 1970-01-01.
pub fn dias(texto: &str) -> Result<i32> {
    let d = NaiveDate::parse_from_str(texto.trim(), "%d/%m/%Y")
        .with_context(|| format!("data inválida: {texto:?}"))?;
    Ok((d - NaiveDate::from_ymd_opt(1970, 1, 1).unwrap()).num_days() as i32)
}

enum Coluna {
    Texto(StringBuilder),
    Valor(Decimal128Builder),
    Data(Date32Builder),
}

impl Coluna {
    fn novo(tipo: Tipo) -> Self {
        match tipo {
            Tipo::Texto => Coluna::Texto(StringBuilder::new()),
            Tipo::Valor => Coluna::Valor(
                Decimal128Builder::new()
                    .with_precision_and_scale(18, 2)
                    .unwrap(),
            ),
            Tipo::Data => Coluna::Data(Date32Builder::new()),
        }
    }

    fn push(&mut self, campo: &str) -> Result<()> {
        let vazio = campo.trim().is_empty();
        match self {
            Coluna::Texto(b) if vazio => b.append_null(),
            Coluna::Texto(b) => b.append_value(campo),
            Coluna::Valor(b) if vazio => b.append_null(),
            Coluna::Valor(b) => b.append_value(centavos(campo)?),
            Coluna::Data(b) if vazio => b.append_null(),
            Coluna::Data(b) => b.append_value(dias(campo)?),
        }
        Ok(())
    }

    fn finish(&mut self) -> ArrayRef {
        match self {
            Coluna::Texto(b) => Arc::new(b.finish()),
            Coluna::Valor(b) => Arc::new(b.finish()),
            Coluna::Data(b) => Arc::new(b.finish()),
        }
    }
}

/// Primeiros bytes válidos em UTF-8 → UTF-8; senão, Windows-1252 (superconjunto prático do Latin-1).
fn parece_utf8(amostra: &[u8]) -> bool {
    match std::str::from_utf8(amostra) {
        Ok(_) => true,
        Err(e) => e.error_len().is_none(), // só um caractere cortado no fim da amostra
    }
}

/// Lê o CSV de `entrada` e escreve Parquet em `saida`. Retorna o número de linhas.
pub fn normalizar(mut entrada: impl Read, saida: impl Write + Send) -> Result<usize> {
    let mut amostra = vec![0u8; 64 * 1024];
    let n = entrada.read(&mut amostra)?;
    amostra.truncate(n);
    let encoding = if parece_utf8(&amostra) {
        UTF_8
    } else {
        WINDOWS_1252
    };
    let decodificado = DecodeReaderBytesBuilder::new()
        .encoding(Some(encoding))
        .build(std::io::Cursor::new(amostra).chain(entrada));

    let mut csv = csv::ReaderBuilder::new()
        .delimiter(b';')
        .from_reader(decodificado);
    let cabecalhos: Vec<String> = csv
        .headers()?
        .iter()
        .map(|h| h.trim().to_string())
        .collect();
    let tipos: Vec<Tipo> = cabecalhos.iter().map(|h| tipo_da_coluna(h)).collect();
    let schema = Arc::new(Schema::new(
        cabecalhos
            .iter()
            .zip(&tipos)
            .map(|(h, t)| {
                let dt = match t {
                    Tipo::Texto => DataType::Utf8,
                    Tipo::Valor => DataType::Decimal128(18, 2),
                    Tipo::Data => DataType::Date32,
                };
                Field::new(h, dt, true)
            })
            .collect::<Vec<_>>(),
    ));

    let props = WriterProperties::builder()
        .set_compression(Compression::SNAPPY)
        .build();
    let mut writer = ArrowWriter::try_new(saida, schema.clone(), Some(props))?;
    let mut colunas: Vec<Coluna> = tipos.iter().map(|&t| Coluna::novo(t)).collect();
    let mut no_lote = 0;
    let mut total = 0;

    let mut registro = csv::StringRecord::new();
    while csv.read_record(&mut registro)? {
        let linha = total + 2; // +1 cabeçalho, +1 base 1
        if registro.len() != colunas.len() {
            bail!(
                "linha {linha}: {} campos, esperado {}",
                registro.len(),
                colunas.len()
            );
        }
        for ((col, campo), nome) in colunas.iter_mut().zip(registro.iter()).zip(&cabecalhos) {
            col.push(campo)
                .with_context(|| format!("linha {linha}, coluna {nome:?}"))?;
        }
        no_lote += 1;
        total += 1;
        if no_lote == LOTE {
            writer.write(&lote(&schema, &mut colunas)?)?;
            no_lote = 0;
        }
    }
    if no_lote > 0 {
        writer.write(&lote(&schema, &mut colunas)?)?;
    }
    writer.close()?;
    Ok(total)
}

fn lote(schema: &Arc<Schema>, colunas: &mut [Coluna]) -> Result<RecordBatch> {
    Ok(RecordBatch::try_new(
        schema.clone(),
        colunas.iter_mut().map(Coluna::finish).collect(),
    )?)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn valores_pt_br() {
        assert_eq!(centavos("1.234,56").unwrap(), 123456);
        assert_eq!(centavos("-1.234,5").unwrap(), -123450);
        assert_eq!(centavos("0,00").unwrap(), 0);
        assert_eq!(centavos("489360890,39").unwrap(), 48936089039);
        assert_eq!(centavos("12").unwrap(), 1200);
        for ruim in ["", "abc", "1,234", "1.2,3,4", "Sem informação", "-"] {
            assert!(centavos(ruim).is_err(), "{ruim:?} deveria falhar");
        }
    }

    #[test]
    fn datas() {
        assert_eq!(dias("01/01/1970").unwrap(), 0);
        assert_eq!(dias("31/12/2025").unwrap(), 20453);
        assert!(dias("2025-12-31").is_err());
    }

    #[test]
    fn tipos_pelo_cabecalho() {
        assert_eq!(tipo_da_coluna("VALOR TRANSFERIDO"), Tipo::Valor);
        assert_eq!(tipo_da_coluna("Valor Empenhado"), Tipo::Valor);
        assert_eq!(tipo_da_coluna("DATA INÍCIO VIGÊNCIA"), Tipo::Data);
        assert_eq!(tipo_da_coluna("NOME MUNICÍPIO"), Tipo::Texto);
    }
}
