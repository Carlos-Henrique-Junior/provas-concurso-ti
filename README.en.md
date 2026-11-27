# 📚 Provas Concurso TI — Crawler & Organizer

> Automatic tools to download and organize public service exam papers in the **Information Technology** field, with a focus on the **Hospital de Bonsucesso / EBSERH** exam.

---

## 🎯 Objective

This project automates two essential tasks for anyone preparing for IT public service exams:

1. **Download** all IT exam papers available on PCI Concursos
2. **Organize** the PDFs automatically by content/subject

---

## 📁 Project Structure

```
provas-concurso-ti/
│
├── main.py                  # Crawler — downloads the exam papers from PCI Concursos
├── organizar_provas.py      # Organizer — separates PDFs by content
├── tests/                   # Tests (pytest)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## ⚙️ How to Use

### 1. Clone the repository

```bash
git clone https://github.com/Carlos-Henrique-Junior/provas-concurso-ti.git
cd provas-concurso-ti
```

### 2. Install the dependencies

```bash
pip install -r requirements.txt
```

### 3. Download the exam papers

```bash
python main.py
```

The exam papers will be saved in `PROVAS_TI_BRASIL/` separated by category.

### 4. Organize the PDFs by content

```bash
python organizar_provas.py
```

The PDFs will be copied to `PROVAS_ORGANIZADAS/` with the following structure:

```
PROVAS_ORGANIZADAS/
├── 🏅 BONSUCESSO e EBSERH/
├── 📡 Redes e Infraestrutura/
├── 🔐 Segurança da Informação/
├── 🗄️ Banco de Dados/
├── 💻 Desenvolvimento de Sistemas/
├── 🖥️ Sistemas Operacionais/
├── 📋 Governança e Gestão de TI/
├── ☁️ Cloud Computing/
├── ⚖️ Legislação e Direito Digital/
├── 🧮 Raciocínio Lógico e Matemática/
├── ✅ Gabaritos/
├── 📄 Editais e Documentos/
└── 📦 Outros/
```

> ✅ After confirming that everything was copied correctly, the `PROVAS_TI_BRASIL/` folder can be deleted.

---

## 🚀 Features

### `main.py` — Crawler
- Automatically crawls all IT exam paper pages on PCI Concursos
- Automatically detects the end of pages
- Automatic retry on connection failure
- Parallel downloads (5 simultaneous)
- Separates Bonsucesso/EBSERH exam papers with priority
- Full log saved in `download_log.txt`

### `organizar_provas.py` — Organizer
- Reads the internal content of each PDF with PyMuPDF
- Classifies by keywords (works offline)
- Optional AI support (Google Gemini) for more accurate classification
- Parallel processing
- Does not delete the originals (makes a copy)
- Log saved in `organizar_log.txt`

---

## 🔑 AI Classification (optional)

To enable even more accurate classification with Google Gemini (free):

1. Go to [aistudio.google.com](https://aistudio.google.com/app/apikey) and generate a free key
2. Set the environment variable `GEMINI_API_KEY`:

```bash
export GEMINI_API_KEY="your-key-here"
```

> Alternative: edit `GEMINI_API_KEY` directly in `organizar_provas.py`.

---

## 📦 Dependencies

| Library | Use |
|---|---|
| `requests` | HTTP requests for the crawler |
| `beautifulsoup4` | HTML parser for the pages |
| `pymupdf` | Text extraction from the PDFs |
| `google-generativeai` | AI classification (optional) |

---

## 📊 Results

- **+7,700 exam papers** downloaded from PCI Concursos
- Organized into **12 categories** by content
- Priority for **Hospital de Bonsucesso / EBSERH** exam papers

---

## 👤 Author

**Carlos Henrique Junior**
- GitHub: [@Carlos-Henrique-Junior](https://github.com/Carlos-Henrique-Junior)

---

## ⚠️ Legal Notice

This project is for educational purposes and public service exam study only. The downloaded PDFs are in the public domain and made freely available by PCI Concursos.

---

⭐ If this project helped you in your studies, leave a star on the repository!