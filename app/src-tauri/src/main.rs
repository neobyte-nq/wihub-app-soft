// WiHub · Bibliothèque (Tauri 2): fereastra cu paginile din ../ui + Meilisearch pornit local, doar pe 127.0.0.1.
// Nicio conexiune în afara calculatorului: Meilisearch rulează cu --no-analytics, iar paginile sunt în aplicație.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::{Duration, Instant};

const PORT: u16 = 7781;

/// Folderul WIHUB-APP-SOFT, ținut pentru Piper.
struct Baza(PathBuf);

struct Meili {
    adresa: String,
    cheie: String,
    proces: Mutex<Option<Child>>,
}

/// Folderul WIHUB-APP-SOFT (unde sunt date/ și terti/): WIHUB_SOFT_DIR, altfel urcă de lângă program până îl găsește.
fn folder_baza() -> PathBuf {
    if let Ok(d) = std::env::var("WIHUB_SOFT_DIR") {
        return PathBuf::from(d);
    }
    let mut pornire: Vec<PathBuf> = vec![];
    if let Ok(exe) = std::env::current_exe() {
        pornire.push(exe);
    }
    pornire.push(PathBuf::from(env!("CARGO_MANIFEST_DIR")));
    for p in pornire {
        for d in p.ancestors() {
            if d.join("date").join("meili.cheie").exists() {
                return d.to_path_buf();
            }
        }
    }
    PathBuf::from(".")
}

fn merge(adresa: &str) -> bool {
    ureq::get(&format!("{adresa}/health")).call().is_ok()
}

fn porneste_meili(baza: &Path) -> Meili {
    let adresa = format!("http://127.0.0.1:{PORT}");
    let cheie = std::fs::read_to_string(baza.join("date").join("meili.cheie"))
        .unwrap_or_default()
        .trim()
        .to_string();
    let bin = std::env::var("WIHUB_MEILI_BIN")
        .map(PathBuf::from)
        .unwrap_or_else(|_| baza.join("terti").join("meilisearch").join("meilisearch-linux-amd64"));
    let mut proces = None;
    if !merge(&adresa) {
        let jurnal = std::fs::OpenOptions::new()
            .create(true)
            .append(true)
            .open(baza.join("date").join("meili-app.log"));
        let mut cmd = Command::new(&bin);
        cmd.arg("--db-path").arg(baza.join("date").join("meili"))
            .arg("--http-addr").arg(format!("127.0.0.1:{PORT}"))
            .arg("--master-key").arg(&cheie)
            .arg("--no-analytics")
            .arg("--env").arg("production")
            .current_dir(baza.join("date"))
            .env("MEILI_NO_ANALYTICS", "true")
            .stdin(Stdio::null());
        match jurnal {
            Ok(f) => {
                let f2 = f.try_clone().ok();
                cmd.stdout(f);
                if let Some(f2) = f2 {
                    cmd.stderr(f2);
                }
            }
            Err(_) => {
                cmd.stdout(Stdio::null()).stderr(Stdio::null());
            }
        }
        match cmd.spawn() {
            Ok(c) => proces = Some(c),
            Err(e) => eprintln!("Meilisearch nu a pornit ({}): {e}", bin.display()),
        }
    }
    Meili { adresa, cheie, proces: Mutex::new(proces) }
}

#[tauri::command]
fn cauta(q: String, m: tauri::State<'_, Meili>) -> Result<serde_json::Value, String> {
    let q: String = q.chars().take(200).collect();
    let pana = Instant::now() + Duration::from_secs(15);
    while !merge(&m.adresa) {
        if Instant::now() > pana {
            return Err("Meilisearch ne répond pas".into());
        }
        std::thread::sleep(Duration::from_millis(200));
    }
    let corp = serde_json::json!({
        "q": q, "limit": 20,
        "attributesToHighlight": ["text"], "attributesToCrop": ["text"], "cropLength": 40,
        "highlightPreTag": "<em>", "highlightPostTag": "</em>"
    });
    let mut r = ureq::post(&format!("{}/indexes/pasaje/search", m.adresa))
        .header("Authorization", &format!("Bearer {}", m.cheie))
        .send_json(&corp)
        .map_err(|e| e.to_string())?;
    r.body_mut().read_json::<serde_json::Value>().map_err(|e| e.to_string())
}

/// Citire cu voce (Piper, local): primește un text scurt și limba cărții, întoarce sunetul WAV.
#[tauri::command]
fn voce(text: String, limba: String, b: tauri::State<'_, Baza>) -> Result<tauri::ipc::Response, String> {
    use std::io::{Read, Write};
    let text: String = text.chars().take(2000).collect();
    let nume = match limba.as_str() {
        "fr" | "fra" | "fre" => "fr_FR-siwis-medium",
        "ro" | "ron" | "rum" => "ro_RO-mihai-medium",
        _ => "en_US-ljspeech-medium",
    };
    let piper = b.0.join("terti").join("piper");
    let model = piper.join("voci").join(format!("{nume}.onnx"));
    let cfg: serde_json::Value = serde_json::from_str(
        &std::fs::read_to_string(piper.join("voci").join(format!("{nume}.onnx.json"))).map_err(|e| e.to_string())?,
    ).map_err(|e| e.to_string())?;
    let rata = cfg["audio"]["sample_rate"].as_u64().unwrap_or(22050) as u32;
    let dir = piper.join("x86_64").join("piper");
    let mut c = Command::new(dir.join("piper"))
        .arg("--model").arg(&model)
        .arg("--output_raw")
        .arg("--quiet")
        .env("LD_LIBRARY_PATH", &dir)
        .stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::null())
        .spawn().map_err(|e| format!("Piper nu pornește: {e}"))?;
    c.stdin.take().unwrap().write_all(text.replace('\n', " ").as_bytes()).map_err(|e| e.to_string())?;
    let mut pcm = Vec::new();
    c.stdout.take().unwrap().read_to_end(&mut pcm).map_err(|e| e.to_string())?;
    c.wait().map_err(|e| e.to_string())?;
    // antet WAV: PCM 16 biți, mono
    let mut wav = Vec::with_capacity(44 + pcm.len());
    let n = pcm.len() as u32;
    wav.extend_from_slice(b"RIFF"); wav.extend_from_slice(&(36 + n).to_le_bytes());
    wav.extend_from_slice(b"WAVEfmt "); wav.extend_from_slice(&16u32.to_le_bytes());
    wav.extend_from_slice(&1u16.to_le_bytes()); wav.extend_from_slice(&1u16.to_le_bytes());
    wav.extend_from_slice(&rata.to_le_bytes()); wav.extend_from_slice(&(rata * 2).to_le_bytes());
    wav.extend_from_slice(&2u16.to_le_bytes()); wav.extend_from_slice(&16u16.to_le_bytes());
    wav.extend_from_slice(b"data"); wav.extend_from_slice(&n.to_le_bytes());
    wav.extend_from_slice(&pcm);
    Ok(tauri::ipc::Response::new(wav))
}

/// Doar pentru test (WIHUB_AUTOTEST=<fișier>): pagina autotest.html trimite rezultatul aici; îl scriem și închidem aplicația.
#[tauri::command]
fn scrie_test(text: String, app: tauri::AppHandle) -> Result<(), String> {
    let f = std::env::var("WIHUB_AUTOTEST").map_err(|_| "autotest oprit".to_string())?;
    std::fs::write(&f, text).map_err(|e| e.to_string())?;
    app.exit(0);
    Ok(())
}

fn main() {
    let baza = folder_baza();
    let meili = porneste_meili(&baza);
    let baza_voce = Baza(baza.clone());
    let app = tauri::Builder::default()
        .manage(meili)
        .manage(baza_voce)
        .invoke_handler(tauri::generate_handler![cauta, voce, scrie_test])
        .setup(|app| {
            use tauri::Manager;
            if std::env::var("WIHUB_AUTOTEST").is_ok() {
                if let Some(w) = app.get_webview_window("main") {
                    let _ = w.eval("location.href = 'autotest.html'");
                }
            }
            Ok(())
        })
        .build(tauri::generate_context!())
        .expect("eroare la pornirea aplicației");
    app.run(|h, e| {
        if let tauri::RunEvent::Exit = e {
            use tauri::Manager;
            if let Some(mut c) = h.state::<Meili>().proces.lock().unwrap().take() {
                let _ = c.kill();
                let _ = c.wait();
            }
        }
    });
}
