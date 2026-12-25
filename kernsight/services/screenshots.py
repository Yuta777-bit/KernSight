from uuid import uuid4

from ..core.config import resolve_local


def directory(store, p):
    store.project(p)
    return resolve_local(resolve_local(store.root, store.cfg.paths.screenshots), str(p))


def read_image(path, thumbnail=False):
    from PIL import Image

    if not path.is_file():
        raise ValueError("Screenshot file is missing")
    if path.stat().st_size > 32000000:
        raise ValueError("Image exceeds 32 MB")
    with Image.open(path, formats=("PNG", "JPEG")) as image:
        if image.width * image.height > 16000000:
            raise ValueError("Image exceeds 16 megapixels")
        if thumbnail:
            image.thumbnail((288, 180))
        return image.convert("RGBA")


def attach(store, p, key, path):
    store.project(p, True)
    row = store.one(
        """SELECT run FROM observations o JOIN runs r ON o.run=r.id WHERE o.project=? AND o.key=? AND r.state='Done' ORDER BY run DESC LIMIT 1""",
        p,
        key,
    )
    img = read_image(path)
    folder = directory(store, p)
    folder.mkdir(parents=True, exist_ok=True)
    name = uuid4().hex + ".png"
    out = resolve_local(folder, name)
    with out.open("xb") as stream:
        img.save(stream, "PNG")
    with store.db:
        store.db.execute(
            "INSERT INTO attachments VALUES(?,?,?,?)", (p, row["run"], key, name)
        )
        store.audit(p, "Screenshot attached", row["run"])
    return name


def gallery(store, p, offset=0):
    return store.rows(
        """SELECT json_extract(o.payload,'$.screenshot') reference,json_extract(o.payload,'$.host') host,json_extract(o.payload,'$.check') 'check',o.run FROM observations o JOIN runs r ON r.id=o.run WHERE o.project=? AND r.state='Done' AND json_extract(o.payload,'$.screenshot')!=''
 UNION ALL SELECT a.name,json_extract(o.payload,'$.host'),json_extract(o.payload,'$.check'),a.run FROM attachments a JOIN observations o ON a.run=o.run AND a.key=o.key WHERE a.project=? ORDER BY 4 DESC LIMIT 51 OFFSET ?""",
        p,
        p,
        offset,
    )
