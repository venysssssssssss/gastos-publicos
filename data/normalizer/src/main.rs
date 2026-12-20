use std::fs::File;
use std::io::{BufReader, BufWriter, Read};

use anyhow::{Context, Result, bail};

/// uso: normalizer <entrada.csv | -> <saida.parquet>   (`-` lê da entrada padrão)
fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let [_, entrada, saida] = args.as_slice() else {
        bail!("uso: normalizer <entrada.csv | -> <saida.parquet>");
    };
    let leitor: Box<dyn Read> = if entrada == "-" {
        Box::new(BufReader::new(std::io::stdin().lock()))
    } else {
        Box::new(BufReader::new(
            File::open(entrada).with_context(|| format!("abrindo {entrada}"))?,
        ))
    };
    // escreve em .tmp e renomeia: Parquet pela metade nunca fica com o nome final
    let tmp = format!("{saida}.tmp");
    let escritor = BufWriter::new(File::create(&tmp).with_context(|| format!("criando {tmp}"))?);
    match normalizer::normalizar(leitor, escritor) {
        Ok(linhas) => {
            std::fs::rename(&tmp, saida)?;
            eprintln!("normalizer: {entrada} → {saida} ({linhas} linhas)");
            Ok(())
        }
        Err(e) => {
            let _ = std::fs::remove_file(&tmp);
            Err(e.context(format!("normalizando {entrada}")))
        }
    }
}
