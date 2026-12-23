"""Makes the PDF manuals searchable, page by page. Only handles books it has not done yet."""
import os, re, sqlite3, sys
from concurrent.futures import ProcessPoolExecutor

import pymupdf
from library import FOLDER, PDF_INDEX, Book, manual_titles

pymupdf.TOOLS.mupdf_display_errors(False)
_open = {}


def pdf_paths(book):
    out = []
    for number in range(book.zim.all_entry_count):
        try:
            entry = book.zim.get_entry_by_id(number)
            if not entry.is_redirect and entry.get_item().mimetype == "application/pdf":
                out.append(entry.path)
        except Exception:
            continue
    return out


def read_pdf(job):
    file, path, title, about = job
    if file not in _open:
        _open[file] = Book(file)
    got = _open[file].item(path)
    if not got:
        return job, None, 0
    try:
        pdf = pymupdf.open(stream=got[3], filetype="pdf")
        if pdf.needs_pass and not pdf.authenticate(""):
            return job, None, 0
        pages, empty = [], 0
        for number, page in enumerate(pdf, 1):
            text = re.sub(r"[^\S\n]+", " ", page.get_text()).replace("\x00", "").strip()
            text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
            if len(text) < 40:
                empty += 1
            else:
                pages.append((number, text))
        if not title:
            title = (pdf.metadata or {}).get("title") or ""
            if len(title) < 5 or re.search(r"microsoft word|\.(doc|pdf|tmp|qxd|indd)|untitled|unknown", title, re.I):
                title = re.sub(r"[_\-]+", " ", os.path.basename(path).rsplit(".", 1)[0])
        return (file, path, title.strip(), about), pages, empty
    except Exception:
        return job, None, 0


def main(only=None):
    db = sqlite3.connect(PDF_INDEX)
    db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS pages USING fts5(book UNINDEXED, path UNINDEXED, title, page UNINDEXED, body, tokenize='porter unicode61')")
    db.execute("CREATE TABLE IF NOT EXISTS done(book TEXT PRIMARY KEY, pdfs INT, pages INT, no_text INT)")
    done = {r[0] for r in db.execute("SELECT book FROM done")}
    with ProcessPoolExecutor(3) as pool:
        for name in sorted(os.listdir(FOLDER)):
            if not name.endswith(".zim") or name[:-4] in done or name.startswith(("wikipedia", "mdwiki")) or "stackexchange" in name:
                continue
            file = os.path.join(FOLDER, name)
            book = Book(file)
            titles = manual_titles(book)
            jobs = [(file, p, *titles.get(os.path.basename(p), ("", ""))) for p in pdf_paths(book)]
            pages_in = scans = unreadable = 0
            for job, pages, empty in pool.map(read_pdf, jobs, chunksize=2):
                _, path, title, about = job
                if pages is None:
                    unreadable += 1
                    pages = []
                # page 0 stands for the whole manual, so scanned ones can still be found by name
                rows = [(book.id, path, title, 0, f"{title}. {about}")] if about or not pages else []
                rows += [(book.id, path, title, n, t) for n, t in pages]
                db.executemany("INSERT INTO pages VALUES (?,?,?,?,?)", rows)
                pages_in += len(pages); scans += empty
            db.execute("INSERT INTO done VALUES (?,?,?,?)", (book.id, len(jobs), pages_in, scans))
            db.commit()
            print(f"{book.name}: {len(jobs)} manuals, {pages_in} pages searchable, {scans} picture-only pages, {unreadable} unreadable", flush=True)
    db.close()


if __name__ == "__main__":
    main()
