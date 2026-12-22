#!/usr/bin/env bash
# Terbitkan repo ke GitHub dalam sekali jalan (butuh gh CLI yang sudah login).
#   ./scripts/publish.sh
#   VISIBILITY=private ./scripts/publish.sh
set -euo pipefail

REPO_NAME="${REPO_NAME:-redaksi}"
VISIBILITY="${VISIBILITY:-public}"
DESC="Tutup data pribadi (NIK, nama, alamat) di foto KTP sebelum dibagikan. Offline, CLI + library."
LABEL_GFI="good first issue"

die() { echo "ERROR: $*" >&2; exit 1; }

command -v git >/dev/null || die "git tidak ada"
command -v gh  >/dev/null || die "gh tidak ada. Install: https://cli.github.com"
gh auth status >/dev/null 2>&1 || die "belum login. Jalankan dulu: gh auth login"

if git remote get-url origin >/dev/null 2>&1; then
  echo ">> remote origin sudah ada: $(git remote get-url origin)"
else
  echo ">> membuat repo $REPO_NAME ($VISIBILITY) dan push..."
  gh repo create "$REPO_NAME" --"$VISIBILITY" --source . --remote origin --push --description "$DESC"
fi
git push -u origin HEAD >/dev/null
echo ">> push selesai: $(gh repo view --json url -q .url)"

echo ">> label + Discussions"
gh label create "$LABEL_GFI" --color 7057ff --description "Cocok untuk kontributor pertama" 2>/dev/null || true
gh label create "enhancement" --color a2eeef --description "Fitur atau perbaikan baru" 2>/dev/null || true
gh label create "bug" --color d73a4a --description "Ada yang salah" 2>/dev/null || true
gh label create "tests" --color 0e8a16 --description "Tes" 2>/dev/null || true
gh label create "documentation" --color 0075ca --description "Dokumentasi" 2>/dev/null || true
gh api -X PATCH "repos/$(gh repo view --json nameWithOwner -q .nameWithOwner)" \
  -F has_discussions=true -F has_issues=true -F has_wiki=false >/dev/null 2>&1 || true

issue() { # issue "<judul>" "<label1,label2>" "<body>"
  local title="$1" labels="$2" body="$3"
  if gh issue list --state all --search "$title" --json title -q '.[].title' 2>/dev/null | grep -Fxq "$title"; then
    echo "   skip (sudah ada): $title"
    return
  fi
  gh issue create --title "$title" --body "$body" --label "$labels" >/dev/null
  echo "   + $title"
}

echo ">> membuat issue good first issue"
issue "Dukung gambar input .jpeg dan .webp di CLI" "good first issue,enhancement" \
"Tambahkan dukungan WebP (dan pastikan .jpeg) di \`redact.py\` beserta tes, atau tolak dengan pesan yang jelas."
issue "Opsi --fill mosaik" "good first issue,enhancement" \
"Selain blok hitam, tambahkan \`--fill mosaik\` (pikselasi area kotak) + tes bahwa hasil bukan hitam pekat."
issue "Deteksi orientasi gambar miring 90/180/270 derajat" "good first issue,enhancement" \
"Sebelum OCR, coba 4 orientasi dan pilih yang paling banyak kotak teks/skor OCR tertinggi. Tes dengan KTP yang diputar 180 derajat."
issue "Dukung input PDF satu halaman" "good first issue,enhancement" \
"Ekstra opsional \`redaksi[pdf]\` (pymupdf): PDF -> gambar -> pipeline yang sama. Hasil: gambar atau PDF tersensor."
issue "Laporan CSV untuk banyak file (--report-csv)" "good first issue,enhancement" \
"Tulis satu CSV berisi: file, field yang disensor, jumlah kotak, field tidak ditemukan."
issue "redaksi ktp --dry-run" "good first issue,enhancement" \
"Tampilkan field yang akan disensor tanpa menulis gambar output."
issue "Web UI lokal minimal (redaksi web)" "good first issue,enhancement" \
"Server stdlib di localhost, satu halaman: pilih gambar, preset, tombol sensor, unduh hasil. Tidak ada data keluar dari mesin."
issue "Perbaiki label Jenis Kelamin dan Gol. Darah yang menyatu" "good first issue,bug" \
"Di KTP asli keduanya sering satu baris/kotak OCR. Tulis tes dan usulkan cara memisahkan kotak berdasarkan posisi label Gol. Darah."
issue "Tambah perintah redaksi contoh out.png" "good first issue,enhancement" \
"Perintah untuk menulis KTP sintetis (\`redaksi.contoh.draw_ktp\`) ke path yang diberikan."

echo
echo "Selesai. Cek: $(gh repo view --json url -q .url)"
echo "Langkah berikutnya: rilis PyPI (python -m build && twine upload dist/*) bila ada token PyPI."
