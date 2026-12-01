# Audit Repository dan GitHub

Tanggal audit: 1 Desember 2026. Scope: Phase 11 — repository, `.gitignore`,
secret scan, riwayat commit, dan verifikasi remote.

## 1. Snapshot repository

| Item | Nilai |
|---|---|
| Remote | `https://github.com/maudiaputri15-droid/kompre-inventory.git` |
| Branch aktif | `main` |
| HEAD saat audit | `4fecfb8` — `build: tambahkan Docker dan persistensi SQLite` |
| Status working tree | Bersih; tidak ada file modified/untracked sebelum perbaikan audit |
| Commit pada `main` | 17 commit |
| Author seluruh commit | `maudiaputri15-droid <maudiaputri15-droid@users.noreply.github.com>` |
| Merge commit | Tidak ada |
| Tag | Tidak ada |
| File tracked | 45 file |
| Ukuran object lokal | 201 KiB |
| File tracked terbesar | `app/static/css/style.css` (30.677 byte) |
| File > 100 KiB | Tidak ada |

Histori berisi milestone nyata per phase. Pemetaan commit utama:

| Phase | Commit |
|---|---|
| Inisialisasi struktur | `9f997f9` |
| Analisis dan perencanaan | `20f6224` |
| Fondasi Flask dan SQLite | `4a30ddb` |
| Skema database | `ad7b679` |
| Model OOP | `40d204d` |
| Service inventaris | `ac60b83` |
| REST API | `a24592b` |
| Frontend | `ebda01d` |
| Dokumentasi error handling | `5724b19` |
| Pengujian lengkap | `0230391` |
| Docker dan persistensi | `4fecfb8` |

Commit dokumentasi pendukung di antaranya `041f7cd`, `0079319`, `9621303`,
`52992cb`, `9f135d0`, dan `46895b3`. Tidak ada commit yang dibuat untuk pekerjaan
yang belum selesai.

## 2. Verifikasi GitHub

Metadata diambil dari GitHub REST API publik tanpa token:

| Pemeriksaan | Hasil |
|---|---|
| Repository ditemukan | Ya |
| Visibility | **Public** (`private: false`) |
| Default branch | `main` |
| Bahasa utama | Python |
| Fork | 0 |
| Open issues | 0 |
| License | Tidak ada |
| Description/topics | Kosong |
| `pushed_at` saat audit | `2026-12-01T11:46:51Z` |

Remote diverifikasi dengan `git ls-remote origin refs/heads/main`:
`4fecfb815760a09b4638590a0ad45a93f6f18322`. Local `main` dan
`origin/main` berada pada commit yang sama saat audit.

## 3. Pemeriksaan `.gitignore`

`.gitignore` sudah mencakup:

- Virtualenv: `.venv/`, `venv/`.
- Cache Python/pytest: `__pycache__/`, `*.py[cod]`, `.pytest_cache/`, `.coverage`,
  `htmlcov/`.
- Database test/lokal: `*.db`, `*.db-*`, `*.sqlite`, `*.sqlite-*`, `*.sqlite3`,
  `*.sqlite3-*`.
- Secret: `.env`, `.env.*`, dengan pengecualian `.env.example`.
- Temporary/log: `*.log`, `*.tmp`.
- Editor/IDE: `.idea/`, `.vscode/`.
- Workflow agent: `.superpowers/`, `.worktrees/`.

Temuan: `AGENTS.md`, `opencode.json`, `.opencode/`, `docs/superpowers/`, dan
`docs/PHASE_*_PROGRESS.md` hanya dilindungi oleh `.git/info/exclude` lokal.
File tersebut tidak tracked, tetapi perlindungannya tidak ikut ke clone lain.
Perbaikan: pola internal workflow agent ditambahkan ke `.gitignore`, bersama
file temporary OS `.DS_Store`, `Thumbs.db`, dan `Desktop.ini`.

`git ls-files -ci --exclude-standard` tidak menemukan file tracked yang cocok
dengan aturan ignore. File internal tetap ada di workspace lokal tetapi tidak
akan ikut commit.

## 4. Secret scan

Metode:

```powershell
git grep -n -i -E "password|secret|token|api[_-]?key|PRIVATE KEY|ghp_|github_pat_|sk-"
git log --all -p | Select-String -Pattern "password|secret|token|api[_-]?key|PRIVATE KEY|ghp_|github_pat_|sk-"
git log --all --pretty=format: --name-only --diff-filter=A
```

Hasil:

- Tidak ada kredensial, token, private key, atau file `.env` tracked.
- Satu-satunya kecocokan adalah teks uji yang disengaja:
  `tests/test_api.py` berisi `RuntimeError("secret detail")` untuk memastikan
  detail exception tidak bocor ke respons API.
- Tidak ada file `.env`, `.venv`, database, atau credential yang pernah masuk
  histori tracked.
- Tidak ada secret yang ditemukan pada diff seluruh histori.

## 5. Pemeriksaan file dan integritas

- 45 file tracked; semuanya source, test, konfigurasi, dokumentasi, atau
  placeholder `data/.gitkeep`.
- Tidak ada binary besar, database, virtualenv, cache, atau file hasil build.
- Tidak ada merge commit atau tag yang belum diverifikasi.
- Author dan committer seluruh 17 commit konsisten.
- Remote `origin` hanya memiliki branch `main`; tidak ada branch lokal lain.
- Full suite dijalankan setelah perubahan `.gitignore`: **242 passed in 17.78s**,
  exit code 0. Perubahan Phase 11 hanya menyentuh Git dan dokumentasi, bukan
  kode aplikasi.

## 6. Batasan dan tindak lanjut

- `README.md` sudah ditambahkan pada Phase 12; audit ini tetap mencatat kondisi
  repository saat Phase 11.
- Repository belum memiliki license, description, atau topics. Ini tidak
  menghalangi fungsi proyek dan tidak diubah tanpa kebutuhan eksplisit.
- Tidak ada CI/CD; di luar scope proyek pembelajaran ini.
- Review independen masih terblokir (`Permission denied: subagent`), sehingga
  audit ini dilakukan sendiri dengan perintah Git, pemindaian tracked files,
  dan metadata GitHub.
- Verifikasi remote setelah commit Phase 11 dicatat pada laporan akhir phase.

Status: audit lokal selesai dan perbaikan `.gitignore` siap di-commit. Commit
Phase 11 kemudian dipush dan diverifikasi terhadap `origin/main`.