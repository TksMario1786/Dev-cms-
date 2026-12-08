import copy
import html
import re
from io import BytesIO
from typing import Any, Dict, Iterable, List, Optional
from zipfile import ZIP_DEFLATED, ZipFile

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from sqlalchemy.orm import Session

from app.landing.domain.defaults import DEFAULT_LANDING_CONFIG
from app.landing.infrastructure.sqlalchemy_landing_repository import SqlAlchemyLandingConfigRepository
from app.posts.infrastructure.orm import PostModel
from app.shared.infrastructure.database import get_db

router = APIRouter(prefix="/api/static", tags=["Static Site Generator"])

_DATA_IMAGE_PATTERN = re.compile(
    r"^data:image/[A-Za-z0-9.+-]+;base64,[A-Za-z0-9+/=\s]+$"
)

_STYLE = """
:root { color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #172033; background: #f5f7fb; }
* { box-sizing: border-box; }
body { margin: 0; line-height: 1.65; }
a { color: #3157c8; }
.shell { width: min(100% - 2rem, 960px); margin: 0 auto; }
header { padding: 4rem 0 2rem; }
header h1 { margin: .25rem 0; font-size: clamp(2rem, 6vw, 3.5rem); line-height: 1.12; }
.eyebrow, .meta { color: #65708a; }
.hero { display: flex; align-items: center; gap: 2rem; }
.avatar { width: 144px; height: 144px; flex: 0 0 144px; object-fit: cover; border-radius: 50%; background: #e2e8f5; }
main { padding-bottom: 4rem; }
section { margin: 2.5rem 0; }
h2 { line-height: 1.25; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1rem; }
.card, article, .callout { padding: 1.25rem; border: 1px solid #e1e6f0; border-radius: 14px; background: #fff; }
.card h3 { margin-top: 0; }
.tags { display: flex; flex-wrap: wrap; gap: .5rem; padding: 0; list-style: none; }
.tags li { padding: .2rem .65rem; border-radius: 999px; background: #eaf0ff; color: #2947a5; font-size: .9rem; }
.post { margin: 1rem 0; }
.post h2 { margin: 0; }
pre { overflow-x: auto; padding: 1rem; border-radius: 10px; background: #172033; color: #f6f7fb; }
code { font-family: ui-monospace, SFMono-Regular, Consolas, monospace; }
figure { margin: 1.5rem 0; }
figure img { max-width: 100%; height: auto; border-radius: 10px; }
@media (max-width: 600px) { .hero { align-items: flex-start; flex-direction: column; } }
"""


def _text(value: Any) -> str:
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def _safe_url(value: Any, *, allow_data_image: bool = False) -> Optional[str]:
    if not isinstance(value, str):
        return None
    url = value.strip()
    lowered = url.lower()
    if allow_data_image and _DATA_IMAGE_PATTERN.fullmatch(url):
        return url
    if lowered.startswith(("https://", "http://")):
        return url
    if url.startswith(("/", "./", "../", "#")) and not url.startswith("//"):
        return url
    return None


def _document(title: Any, body: str) -> str:
    return (
        "<!doctype html>\n"
        '<html lang="es">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{_text(title)}</title>\n<style>{_STYLE}</style>\n"
        "</head>\n<body>\n"
        f"{body}\n"
        "</body>\n</html>"
    )


def _as_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def _landing_html(db: Session) -> str:
    stored = SqlAlchemyLandingConfigRepository(db).get()
    config: Dict[str, Any] = stored if isinstance(stored, dict) else copy.deepcopy(DEFAULT_LANDING_CONFIG)

    profile_image = _safe_url(
        config.get("profileImage") or config.get("profilePhoto") or config.get("avatar"),
        allow_data_image=True,
    )
    image_markup = (
        f'<img class="avatar" src="{_text(profile_image)}" alt="Foto de perfil">'
        if profile_image
        else '<div class="avatar" role="img" aria-label="Foto de perfil"></div>'
    )
    name = config.get("heroTitle") or config.get("name") or "Bienvenido"
    subtitle = config.get("heroSubtitle") or config.get("subtitle") or ""

    biography = config.get("biography") or config.get("aboutBody")
    if not biography:
        about_items = _as_list(config.get("aboutItems"))
        biography = " ".join(
            item.get("body", "")
            for item in about_items
            if isinstance(item, dict) and isinstance(item.get("body", ""), str)
        )
    about_heading = config.get("aboutHeading") or "Sobre mí"

    skills = _as_list(config.get("skills"))
    if not skills:
        skills = [
            technology
            for item in _as_list(config.get("stackItems"))
            if isinstance(item, dict)
            for technology in _as_list(item.get("techs"))
        ]
    skills_markup = "".join(f"<li>{_text(skill)}</li>" for skill in skills if skill is not None)

    project_cards = []
    for project in _as_list(config.get("projects")):
        if not isinstance(project, dict):
            continue
        technologies = project.get("technologies") or project.get("techs") or []
        technology_markup = "".join(f"<li>{_text(item)}</li>" for item in _as_list(technologies))
        title = project.get("title") or project.get("name") or "Proyecto"
        description = project.get("description") or project.get("body") or ""
        github_url = _safe_url(
            project.get("github") or project.get("githubUrl") or project.get("repository")
        )
        github_markup = (
            f'<p><a href="{_text(github_url)}" rel="noopener noreferrer">Ver en GitHub</a></p>'
            if github_url
            else ""
        )
        project_cards.append(
            '<article class="card">'
            f"<h3>{_text(title)}</h3><p>{_text(description)}</p>"
            f'<ul class="tags">{technology_markup}</ul>{github_markup}</article>'
        )

    certificate_cards = []
    for certificate in _as_list(config.get("certificates") or config.get("certifications")):
        if not isinstance(certificate, dict):
            continue
        title = certificate.get("title") or certificate.get("name") or "Certificado"
        issuer = certificate.get("issuer") or certificate.get("organization") or ""
        issued = certificate.get("date") or certificate.get("issuedAt") or ""
        certificate_url = _safe_url(certificate.get("url") or certificate.get("link"))
        link_markup = (
            f'<p><a href="{_text(certificate_url)}" rel="noopener noreferrer">Ver certificado</a></p>'
            if certificate_url
            else ""
        )
        certificate_cards.append(
            '<article class="card">'
            f"<h3>{_text(title)}</h3><p>{_text(issuer)}</p><p>{_text(issued)}</p>{link_markup}</article>"
        )

    body = (
        '<div class="shell"><header><div class="hero">'
        f'{image_markup}<div><p class="eyebrow">{_text(config.get("heroBadge", ""))}</p>'
        f"<h1>{_text(name)}</h1><p>{_text(subtitle)}</p></div></div></header><main>"
        f'<section><h2>{_text(about_heading)}</h2><p>{_text(biography)}</p></section>'
        f'<section><h2>{_text(config.get("stackHeading") or "Habilidades")}</h2>'
        f'<ul class="tags">{skills_markup}</ul></section>'
        f'<section><h2>Proyectos</h2><div class="grid">{"".join(project_cards)}</div></section>'
        f'<section><h2>Certificados</h2><div class="grid">{"".join(certificate_cards)}</div></section>'
        "</main></div>"
    )
    return _document(name, body)


def _post_date(post: PostModel) -> str:
    return post.created_at.strftime("%Y-%m-%d") if post.created_at else ""


def _published_posts(db: Session) -> List[PostModel]:
    return (
        db.query(PostModel)
        .filter(PostModel.status == "published")
        .order_by(PostModel.created_at.desc().nullslast(), PostModel.id.desc())
        .all()
    )


def _blog_html(posts: Iterable[PostModel]) -> str:
    cards = []
    for post in posts:
        cards.append(
            '<article class="post">'
            f'<p class="meta">{_text(post.category)} · {_text(post.author)} · {_text(_post_date(post))}</p>'
            f"<h2>{_text(post.title)}</h2><p>{_text(post.excerpt)}</p>"
            f'<a href="posts/post-{_text(post.id)}.html">Leer artículo</a>'
            "</article>"
        )
    body = (
        '<div class="shell"><header><p class="eyebrow">DevBlog</p><h1>Artículos publicados</h1></header>'
        f'<main>{"".join(cards) if cards else "<p>Aún no hay artículos publicados.</p>"}</main></div>'
    )
    return _document("Blog", body)


def _render_block(block: Any) -> str:
    if not isinstance(block, dict):
        return ""
    block_type = block.get("type")
    text = block.get("text", "")
    if block_type == "h2":
        return f"<h2>{_text(text)}</h2>"
    if block_type == "h3":
        return f"<h3>{_text(text)}</h3>"
    if block_type == "callout":
        return f'<aside class="callout">{_text(text)}</aside>'
    if block_type == "code":
        return f"<pre><code>{_text(block.get('code', ''))}</code></pre>"
    if block_type == "image":
        image_url = _safe_url(block.get("url"), allow_data_image=True)
        if not image_url:
            return ""
        alt = block.get("alt") or text
        return f'<figure><img src="{_text(image_url)}" alt="{_text(alt)}"></figure>'
    if block_type == "video":
        video_url = _safe_url(block.get("url"))
        if not video_url:
            return ""
        return f'<p><a href="{_text(video_url)}" rel="noopener noreferrer">Ver video</a></p>'
    if text:
        return f"<p>{_text(text)}</p>"
    return ""


def _render_content(content: Any, blocks: Any) -> str:
    structured = _as_list(blocks)
    if structured:
        return "".join(_render_block(block) for block in structured)

    rendered = []
    in_code = False
    code_lines: List[str] = []
    for line in str(content or "").splitlines():
        if line.strip().startswith("```"):
            if in_code:
                rendered.append(f"<pre><code>{_text(chr(10).join(code_lines))}</code></pre>")
                code_lines = []
            in_code = not in_code
            continue
        if in_code:
            code_lines.append(line)
        elif line.startswith("### "):
            rendered.append(f"<h3>{_text(line[4:])}</h3>")
        elif line.startswith("## "):
            rendered.append(f"<h2>{_text(line[3:])}</h2>")
        elif line.startswith("> "):
            rendered.append(f'<aside class="callout">{_text(line[2:])}</aside>')
        elif line.startswith("[imagen]: "):
            rendered.append(_render_block({"type": "image", "url": line[10:]}))
        elif line.startswith("[video]: "):
            rendered.append(_render_block({"type": "video", "url": line[9:]}))
        elif line.strip():
            rendered.append(f"<p>{_text(line)}</p>")
    if in_code:
        rendered.append(f"<pre><code>{_text(chr(10).join(code_lines))}</code></pre>")
    return "".join(rendered)


def _post_html(post: PostModel) -> str:
    body = (
        '<div class="shell"><header><p class="meta">'
        f'{_text(post.category)} · {_text(post.author)} · {_text(_post_date(post))}'
        f'</p><h1>{_text(post.title)}</h1><p>{_text(post.excerpt)}</p></header>'
        f"<main>{_render_content(post.content, post.blocks)}</main></div>"
    )
    return _document(post.title, body)


@router.get("/landing", response_class=HTMLResponse)
def get_static_landing(download: bool = False, db: Session = Depends(get_db)):
    headers = {"Content-Disposition": 'attachment; filename="landing.html"'} if download else None
    return HTMLResponse(content=_landing_html(db), headers=headers)


@router.get("/blog", response_class=HTMLResponse)
def get_static_blog(download: bool = False, db: Session = Depends(get_db)):
    headers = {"Content-Disposition": 'attachment; filename="blog.html"'} if download else None
    return HTMLResponse(content=_blog_html(_published_posts(db)), headers=headers)


@router.get("/posts/{post_id}", response_class=HTMLResponse)
def get_static_post(post_id: int, download: bool = False, db: Session = Depends(get_db)):
    post = db.get(PostModel, post_id)
    if post is None:
        raise HTTPException(status_code=404, detail="Artículo no encontrado")
    headers = (
        {"Content-Disposition": f'attachment; filename="post-{post_id}.html"'} if download else None
    )
    return HTMLResponse(content=_post_html(post), headers=headers)


@router.get("/export-zip")
def export_static_site(db: Session = Depends(get_db)):
    landing = _landing_html(db)
    posts = _published_posts(db)
    archive = BytesIO()
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as zip_file:
        zip_file.writestr("index.html", landing)
        zip_file.writestr("blog.html", _blog_html(posts))
        for post in posts:
            zip_file.writestr(f"posts/post-{post.id}.html", _post_html(post))
    archive.seek(0)
    return StreamingResponse(
        iter((archive.getvalue(),)),
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="devblog-static-site.zip"'},
    )
