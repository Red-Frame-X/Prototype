"""Argosの固定英日モデルを使い、保護表記を翻訳器へ渡さずに日本語化する。"""
from __future__ import annotations

import hashlib
import json
import os
import random
import time
from email.utils import parsedate_to_datetime
from http.client import IncompleteRead
from pathlib import Path
import re
import tempfile
import urllib.request
import urllib.error
import zipfile


class TranslationError(RuntimeError):
    pass


ROOT = Path(__file__).resolve().parents[1]
JAPANESE = re.compile(r'[ぁ-んァ-ヶ一-龠]')
# 固定名称は長いものから照合する。引用・コード・URLは原文のまま残す。
TERMS = (
    'AdGuard Browser Extension MV3', 'AdGuard DNS Custom Rules', 'AdGuard Custom Rules',
    'AdGuard for Android',
    'uB-filter-by-kdroidwin (AdGuard Optimized)', 'NG Word Regex for ChMate',
    'Markdown Notes', 'GitHub Actions', 'Pull Request', 'uBlock Origin',
    'Argos Translate', 'Codex Review', 'UserScript', 'Workflow', 'Commit', 'Branch',
    'Repository', 'README', 'GitHub', 'AdGuard', 'Version', 'AGLint', 'Markdownlint',
    'CI', 'Lint', 'Test', 'Script', 'API', 'PR', 'Issue', 'DNR allow',
    'Prototype', 'Red-Frame-X', 'Python', 'JavaScript', 'TypeScript', 'Node.js',
    'Linux', 'Windows', 'macOS', 'Docker', 'React', 'OpenAI',
    'Yahoo!', 'ExtendedCss', 'Q&A', 'Trusted filters',
    'Speedtest by Ookla',
    'Enhancer for YouTube™', 'Enhancer for YouTube',
    'concurrency group', 'Commit Hook', 'Metadata', 'Committer', 'Bot',
    'pull-requests: read',
    'AGENTS.md', 'CONTRIBUTING.md', 'Actions', 'actionlint', 'Review', 'fixture',
    'Hook', 'title', 'message',
    'body', 'Runner', 'Secret', 'cache', 'hash',
    'npm ci', 'npm run lint:markdown', 'git diff --check',
    'python -m unittest discover -s tests', 'npm run lint:adguard', 'bash scripts/check_workflow_syntax.sh',
    'npm audit', 'source-map-js', 'js-yaml', 'markdownlint-cli2', 'Markdown parser',
    'deepmerge', 'smol-toml', 'Branch protection', 'Pre-release', 'X',
)
GLOSSARY_PATH = ROOT / 'config/argos-glossary.tsv'
TERM_LEFT = r'(?<![A-Za-z0-9_./-])'
TERM_RIGHT = r'(?![A-Za-z0-9_/.-])'


def load_glossary(path):
    """分野別の登録を読み込み、既存表記との衝突も検査する。"""
    seen = {term.casefold() for term in TERMS}
    sections = {}
    section = None
    for number, line in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        if not line or line.startswith('#'):
            continue
        if re.fullmatch(r'\[[A-Za-z /]+\]', line):
            section = line[1:-1]
            if section in sections:
                raise TranslationError(f'用語辞書の分野が重複しています（{number}行目）。')
            sections[section] = {}
            continue
        policy, *fields = line.split('\t')
        if (section is None or policy not in {'A', 'B'}
                or len(fields) != (1 if policy == 'A' else 2)
                or any(not field or field != field.strip() for field in fields)
                or not re.fullmatch(r"[ -~]+", fields[0])
                or not re.search(r'[A-Za-z]', fields[0])
                or (policy == 'B' and not JAPANESE.search(fields[1]))):
            raise TranslationError(f'用語辞書の形式が不正です（{number}行目）。')
        source = fields[0].casefold()
        if source in seen:
            raise TranslationError(f'用語辞書の表記が重複しています（{number}行目）。')
        seen.add(source)
        sections[section][fields[0]] = fields[1] if policy == 'B' else None
    if not sections or any(not entries for entries in sections.values()):
        raise TranslationError('用語辞書に空の分野があります。')
    return sections


GLOSSARY = {term: target for group in load_glossary(GLOSSARY_PATH).values()
            for term, target in group.items()}
GLOSSARY_TRANSLATIONS = {term.casefold(): target for term, target in GLOSSARY.items()
                         if target is not None}
TERM_PATTERN = TERM_LEFT + '(?:' + '|'.join(
    re.escape(term) if GLOSSARY.get(term) is None else '(?ai:' + re.escape(term) + ')'
    for term in sorted((*TERMS, *GLOSSARY), key=len, reverse=True)
) + ')' + TERM_RIGHT

# URL・識別子に重なる場合は、用語より先に原文の構造を保護する。
LITERAL = (
    r"[A-Za-z][A-Za-z0-9+.-]*://[^\s<>]+|"
    r"(?i:mailto:|urn:)[^\s<>]+|"
    r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+|"
    r"(?<![A-Za-z0-9_:])(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}(?![A-Za-z0-9_:])|"
    r"(?<![A-Za-z0-9_:])(?:[0-9a-fA-F]{1,4}:)*[0-9a-fA-F]{0,4}::"
    r"(?:[0-9a-fA-F]{1,4}:)*[0-9a-fA-F]{0,4}(?![A-Za-z0-9_:])|"
    r"(?<![A-Za-z0-9_./:-])(?:[A-Za-z]:[\\/]|/)[A-Za-z0-9_.-]+"
    r"(?:[\\/][A-Za-z0-9_.-]+)*[\\/]?(?![A-Za-z0-9_.-])|"
    r"(?<=（)--[A-Za-z0-9][A-Za-z0-9-]*(?=[ \t）])|"
    r"(?<!\S)--[A-Za-z0-9][A-Za-z0-9-]*(?:=[^\s]+)?(?![A-Za-z0-9_-])|"
    r"(?<!\S)(?:@@|\|\||#@?#|#@?\?#|##\+js)(?!\S)|"
    r"(?<![A-Za-z0-9_])(?:\$[A-Za-z_][A-Za-z_0-9-]*|@[a-z][a-z-]*:[a-z][a-z-]*)(?![A-Za-z0-9_])"
)
STRUCTURED_LINE = re.compile(
    r"^[ \t]*(?:"
    r"(?:@@|\|\|)(?=\S)|[^\s]*#(?:@?\?#|@?#)(?=\S)|"
    r"<!--[\s\S]*-->|//[ \t]*@[A-Za-z]|"
    r"""(?:\{|\[)[ \t]*(?:["'{\[]|\])|"""
    r"\$(?= )|[A-Za-z_][A-Za-z0-9_]*=(?=\S))"
)

HASH_REFERENCE = re.compile(r'(?<![A-Za-z0-9_])[0-9a-fA-F]{7,40}(?![A-Za-z0-9_])')
PROTECTED = re.compile(
    HASH_REFERENCE.pattern + r'|https?://[^\s<>]+|'
    r'(?<![A-Za-z0-9_])(?:[\w.-]+/[\w.-]+)?#\d+(?![A-Za-z0-9_])|'
    + TERM_PATTERN
    # ハイフン付き識別子より先に複合語全体を照合する。
    + r'|(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9_]+(?:-[A-Za-z0-9_]+){2,}(?![A-Za-z0-9_-])'
    + r'|\b(?:[A-Za-z0-9_.-]+(?:/|\.)[A-Za-z0-9_./-]+|v?\d+(?:\.\d+)+(?:[-+][\w.-]+)?|[A-Z][A-Z0-9_]+|'
      r'\w+_\w+|[\w.-]+(?:/|\.)[\w./-]+)\b'
    + r'|(?<![A-Za-z0-9_])[A-Za-z0-9_]*[a-z][A-Z][A-Za-z0-9_]*(?![A-Za-z0-9_])'
)
# 日本語に隣接した略語もASCIIの境界で判定する。Unicodeの\bではJST等を見落とす。
# mainはdomain等の一般語の一部に一致させず、Branch名として独立した表記だけを保持する。
PROTECTED = re.compile(
    PROTECTED.pattern
    + r'|(?<![A-Za-z0-9_./-])(?:main|pre-commit)(?![A-Za-z0-9_./-])'
    + r'|(?<![A-Za-z0-9_])[A-Z][A-Z0-9_]+(?![A-Za-z0-9_])'
)
# 未登録の固有名詞も保守的に保持する。一般説明の先頭に多い語は翻訳する。
PROSE_WORDS = (
    'Update|Fix|Add|Remove|Delete|Rename|Refactor|Improve|Correct|Create|Change|'
    'Ensure|Preserve|Keep|Prevent|Allow|Use|Support|Handle|Check|Validate|Document|'
    'Configure|Enable|Disable|Bump|Pin|Migrate|Replace|Restore|Revert|Merge|Build|'
    'Sync|See|Do|This|The|A|An|In|For|To|With|Without|When|If|It|Please|Note'
)
# Commitで一般的な動詞は活用形も一般説明として扱う。
verb_forms = set(PROSE_WORDS.split('|'))
for verb in ('Update Fix Add Remove Delete Rename Refactor Improve Correct Create Change '
             'Ensure Preserve Prevent Allow Use Support Handle Check Validate Test Document '
             'Configure Enable Disable Bump Migrate Replace Restore Revert Merge Sync').split():
    verb_forms.update((verb + ('d' if verb.endswith('e') else 'ed'),
                       verb + ('es' if verb.endswith('x') else 's'),
                       (verb[:-1] if verb.endswith('e') else verb) + 'ing'))
verb_forms.update(('Kept', 'Keeping', 'Built', 'Building', 'Pinned', 'Pinning',
                   'Did', 'Done', 'Doing', 'Saw', 'Seen', 'Seeing'))
PROSE_WORDS = '|'.join(sorted(verb_forms, key=lambda word: (-len(word), word)))
PROTECTED = re.compile(PROTECTED.pattern + r'|(?<![A-Za-z0-9_])(?!(?:' + PROSE_WORDS
                       + r')(?![A-Za-z0-9_]))[A-Z][a-z]+(?:[\'’]s)?(?![A-Za-z0-9_])')

# Unicodeの\bや\wは隣接する日本語も単語に含めるため、README.md等の
# PathはASCIIの境界・文字集合で先に照合し、拡張子だけが翻訳器へ漏れるのを防ぐ。
# main.protected=false等の設定値も全体を保持し、一般説明中のfalseは保護しない。
PROTECTED = re.compile(
    # 小数を含むピクセル値はPathの照合より先に一体で保持する。
    LITERAL + r'|'
    # 属性の有無を指定するCSSセレクタは、タグ名と属性名を一体で保持する。
    r'(?<![A-Za-z0-9_./:-])[A-Za-z][A-Za-z0-9_-]*\[[A-Za-z_][A-Za-z0-9_-]*\](?![A-Za-z0-9_./:-])|'
    r'(?<![A-Za-z0-9_./-])[0-9]+(?:\.[0-9]+)?px(?![A-Za-z0-9_/-])|'
    # 付録A〜Jなどの範囲表記は日本語文中の識別子として一体で保護する。
    r'(?<![A-Za-z0-9_])[A-Z][〜～][A-Z](?![A-Za-z0-9_])|'
    r'(?<![A-Za-z0-9_./-])(?:[A-Za-z_][A-Za-z0-9_]*\.)+'
    r'[A-Za-z_][A-Za-z0-9_]*=(?:true|false|null|None)(?![A-Za-z0-9_])|'
    r'(?<![A-Za-z0-9_./-])[A-Za-z0-9_.-]+(?:/|\.)[A-Za-z0-9_./-]+'
    r'(?![A-Za-z0-9_./-])|' + PROTECTED.pattern)


def download_model(archive):
    """部分取得を毎回捨て、明示した一時障害だけを最大3回再試行する。"""
    for attempt in range(4):
        try:
            # 認証情報も翻訳対象本文も送信しない。配布先は固定する。
            deadline = time.monotonic() + 120
            with urllib.request.urlopen(urllib.request.Request(
                    'https://argos-net.com/v1/translate-en_ja-1_1.argosmodel',
                    headers={'User-Agent': 'ArgosTranslate/1.11.0'}), timeout=90) as response:
                with archive.open('wb') as output:
                    total = 0
                    while chunk := response.read(1024 * 1024):
                        if time.monotonic() > deadline:
                            raise TimeoutError('モデルの取得時間が上限を超えました。')
                        total += len(chunk)
                        if total > 500_000_000:
                            raise TranslationError('モデルが取得上限を超えました。')
                        output.write(chunk)
            return
        except urllib.error.HTTPError as error:
            if error.code not in {429, 500, 502, 503, 504}:
                raise TranslationError(f'モデル配布先がHTTP {error.code}を返しました。') from None
            delay = 60 * 2 ** attempt if error.code == 429 else 2 ** attempt + random.uniform(0, 1)
            value = error.headers.get('Retry-After')
            if value:
                try:
                    delay = max(0, float(value))
                except ValueError:
                    try:
                        delay = max(0, parsedate_to_datetime(value).timestamp() - time.time())
                    except (ValueError, TypeError, OverflowError):
                        pass
            if attempt == 3 or delay > 60:
                raise TranslationError('モデル取得の再試行上限または待機時間上限に達しました。') from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, IncompleteRead):
            if attempt == 3:
                raise TranslationError('モデル取得の通信失敗が再試行上限に達しました。') from None
            delay = 2 ** attempt + random.uniform(0, 1)
        print(f'RETRY_WAIT: モデル取得 retry={attempt + 1}/3, wait={delay:.1f}s')
        time.sleep(delay)


def archive_digest(archive):
    with archive.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def model_archive(directory, digest, *, recover_cache=False):
    """cacheも毎回hashを検証し、検証済みのarchiveだけを原子的に保存する。"""
    cache = os.environ.get('ARGOS_MODEL_CACHE_DIR')
    archive = Path(cache) / (digest + '.argosmodel') if cache else Path(directory) / 'model.argosmodel'
    if archive.is_file():
        if archive.stat().st_size <= 500_000_000 and archive_digest(archive) == digest:
            return archive
        if not recover_cache:
            raise TranslationError('cache内のモデルのサイズまたはSHA256が不正です。')
        print('CACHE_INVALID: archiveのサイズまたはSHA256が不正です。公式配布元から再取得します。')
    archive.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=archive.parent) as temporary:
        partial = Path(temporary) / 'model.argosmodel'
        download_model(partial)
        if archive_digest(partial) != digest:
            raise TranslationError('モデルのSHA256が一致しません。')
        partial.replace(archive)
    return archive


def load_engine():
    """既定Branchの固定情報だけから取得し、hashとMetadataを確認する。"""
    manifest = json.loads((ROOT / '.github/argos-model.json').read_text())
    digest = manifest.get('sha256')
    if not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise TranslationError('英日モデルのSHA256が未確認です。取得・実物確認後に固定してください。')
    if manifest.get('license_verified') is not True:
        raise TranslationError('英日モデル個別のライセンス確認が未完了です。')
    try:
        import argostranslate.package as package
        import argostranslate.translate as translate
        with tempfile.TemporaryDirectory() as directory:
            archive = model_archive(directory, digest, recover_cache=True)
            if archive_digest(archive) != digest:
                raise TranslationError('モデルのSHA256が一致しません。')
            with zipfile.ZipFile(archive) as zipped:
                names = zipped.namelist()
                if any(Path(name).is_absolute() or '..' in Path(name).parts for name in names):
                    raise TranslationError('モデルに不正なPathがあります。')
                metadata_names = [name for name in names if name.endswith('/metadata.json')]
                if len(metadata_names) != 1:
                    raise TranslationError('モデルのMetadataが一意ではありません。')
                metadata = json.loads(zipped.read(metadata_names[0]))
                if any(metadata.get(key) != value for key, value in
                       {'from_code': 'en', 'to_code': 'ja', 'package_version': '1.1'}.items()):
                    raise TranslationError('モデルの言語・Versionが一致しません。')
            package.install_from_path(archive)
        installed = package.get_installed_packages()
        if len(installed) != 1 or (installed[0].from_code, installed[0].to_code,
                                  installed[0].package_version) != ('en', 'ja', '1.1'):
            raise TranslationError('固定モデル以外がインストールされています。')
        engine = translate.get_translation_from_codes('en', 'ja')
        configure_offline_engine(engine, installed[0])
        return engine.translate
    except TranslationError:
        raise
    except Exception as error:
        # 入力本文・外部応答はログへ出さない。
        raise TranslationError('Argosモデルの取得・検証・初期化に失敗しました。') from error


class RuleSentencizer:
    """学習済みモデルや外部通信を使わない英語の文分割。"""
    def __init__(self):
        import spacy
        self.nlp = spacy.blank('en')
        self.nlp.add_pipe('sentencizer')

    def split_sentences(self, text):
        return [sentence.text for sentence in self.nlp(text).sents]


def configure_offline_engine(engine, installed):
    """旧Stanzaモデルの代わりにspaCyのルールだけで文を区切る。"""
    from argostranslate.translate import PackageTranslation
    backend = engine.underlying
    if not isinstance(backend, PackageTranslation) or backend.pkg.package_path != installed.package_path:
        raise TranslationError('固定モデルの翻訳経路が変わったため停止しました。')
    # Argos 1.11.0のISentenceBoundaryDetectionModelに合わせる。
    # 古いStanzaの重みの書き換えや、別モデルの暗黙の取得を行わない。
    backend.sentencizer = RuleSentencizer()


# 翻訳器に本文の文脈を渡し、保護表記は衝突しない識別子で置き換える。
MARKER = re.compile(r'ZXQ[0-9]+QXZ')
# 式内の文字列と二重の単一引用符を先に消費し、文字列中の }} で閉じない。
# 単一行の式を対象とし、不完全な式は翻訳せず停止する。
ACTION_EXPRESSION = re.compile(r"\$\{\{(?:(?>'(?:''|[^'\r\n])*')|[^'}\r\n]|}(?!}))*}}")
# Markdownのリンクはラベル・リンク先・titleを一体として扱う。
INLINE_LITERAL = re.compile(
    r"""!?\[(?:\\.|[^\[\]\\\r\n])*\]\((?:\\.|[^()\\\r\n]|\([^()\r\n]*\))*\)|"""
    r"""</?[A-Za-z][A-Za-z0-9:-]*(?:[ \t]+(?:[^<>"'\r\n]|"[^"\r\n]*"|'[^'\r\n]*')*)?[ \t]*/?>|"""
    r'(?<![A-Za-z0-9_])/(?:\\.|\[(?:\\.|[^\]\\\r\n])+\]|[^/\[\\\r\n])+/[dgimsuvy]+(?![A-Za-z0-9_])')
ACTION_OR_LITERAL = re.compile(ACTION_EXPRESSION.pattern + '|' + INLINE_LITERAL.pattern)
GLOSSARY_COMMAND = re.compile(r'(Fix|Update|Add|Preserve|Prevent|Improve) (ZXQ[0-9]+QXZ)')
GLOSSARY_VERBS = {'Fix': '修正', 'Update': '更新', 'Add': '追加',
                  'Preserve': '維持', 'Prevent': '防止', 'Improve': '改善'}

# Git公式の基本形式（空行に続く末尾のkey: valueと継続行）を保持する。
# https://git-scm.com/docs/git-interpret-trailers
TRAILER_BLOCK = re.compile(
    r'(?:\r?\n){2}((?:[A-Za-z0-9][A-Za-z0-9-]*:[^\r\n]*'
    r'(?:\r?\n[ \t]+[^ \t\r\n][^\r\n]*)*(?:\r?\n|$))+)[ \t\r\n]*\Z')


def find_trailer_block(text):
    """Note等の一般説明を避け、明示的なMetadata keyを含む末尾だけを扱う。"""
    match = TRAILER_BLOCK.search(text)
    if match and re.search(r'(?m)^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+:', match[1]):
        return match
    return None


TOKENS = re.compile(PROTECTED.pattern + r'|[ぁ-んァ-ヶ一-龠々ー][ぁ-んァ-ヶ一-龠々ー。、！？「」『』…]*')
# 動詞としても使う表記は日本語の行だけで保持し、英語の命令文は翻訳する。
JAPANESE_TOKENS = re.compile(
    # 日本語に直接挟まれた数字始まりの英数字識別子を一体で保持する。
    r'(?<=[ぁ-んァ-ヶ一-龠])[0-9]+[A-Za-z][A-Za-z0-9]*(?=[ぁ-んァ-ヶ一-龠])|'
    # 日本語の検証記録では、検索パターンを含むコマンド全体を先に保護する。
    r'(?<![A-Za-z0-9_./-])node --check(?![A-Za-z0-9_-])|'
    r'(?<![A-Za-z0-9_./-])python[ \t]+scripts/[A-Za-z0-9_-]+\.py(?![A-Za-z0-9_./-])|'
    r'(?<![A-Za-z0-9_./-])python -m unittest discover -s tests -p '
    r"""(?:'[A-Za-z0-9_.*?-]+\.py'|"[A-Za-z0-9_.*?-]+\.py")(?![A-Za-z0-9_./-])|"""
    # 日本語の測定値に続く単位だけを保持する。
    r'(?<=[0-9] )ms(?=[。、]|$)|'
    r'(?<![A-Za-z0-9_./-])(?:Squash merge|Squash|Merge|merge|push)(?![A-Za-z0-9_./-])|'
    r'(?<=DNSの)A(?=応答)|'
    # 日本語の助詞が続く識別子 A だけを保護し、英文の冠詞は翻訳に残す。
    r'(?<![A-Za-z0-9_./:-])A(?=[ \t]+(?:と|だけ|が|を|は|の|に|も|で|へ))|'
    # 日本語に隣接する製品名とHTTPの応答分類をASCII境界で保持する。
    r'(?<![A-Za-z0-9_./-])(?:Pre-release|[1-5]xx)(?![A-Za-z0-9_./-])|'
    r'(?<![A-Za-z0-9_./-])[A-Z]{2,}[A-Z][a-z][A-Za-z0-9]*(?![A-Za-z0-9_./-])|'
    # GitHubの画面名と「B・修正」などの分類記号を日本語の説明中で保持する。
    r'(?<![A-Za-z0-9_./-])(?:Pull Request|PR)[ \t]*の[ \t]*Checks(?![A-Za-z0-9_./-])|'
    r'(?<![A-Za-z0-9_./-])[A-Z](?=・' + JAPANESE.pattern + r')|'
    + TOKENS.pattern)

# CLIのScript名・非公開モジュール名等を、PRごとの製品名辞書へ追加せず扱う。
# ASCIIの文字集合を使い、日本語に隣接する識別子も単独で判定する。
ASCII_IDENTIFIER = (r'(?<![A-Za-z0-9_./:-])\.?[A-Za-z_][A-Za-z0-9_-]*'
                    r'(?:[.:][A-Za-z0-9_-]+)*(?![A-Za-z0-9_./:-])')
IDENTIFIER_CANDIDATES = re.compile(
    '(?P<known>' + TOKENS.pattern + ')|(?P<identifier>' + ASCII_IDENTIFIER + ')')
JAPANESE_IDENTIFIER_CANDIDATES = re.compile(
    '(?P<known>' + JAPANESE_TOKENS.pattern + ')|(?P<identifier>' + ASCII_IDENTIFIER + ')')
PROSE_IDENTIFIERS = {word.casefold() for word in PROSE_WORDS.split('|')}
PROSE_IDENTIFIERS.update(('and', 'or', 'not', 'is', 'are', 'was', 'were', 'be', 'has', 'have'))


def is_embedded_identifier(line, start, end):
    """日本語に直接挟まれた単独の英字表記を判定する。"""
    if start == 0 or end == len(line):
        return False
    word = line[start:end]
    if not re.fullmatch(r'[A-Z][A-Za-z0-9_-]*', word):
        return False
    if word.casefold() in {
        'a', 'an', 'the', 'and', 'or', 'not',
        'is', 'are', 'was', 'were', 'be',
        'has', 'have', 'it',
    }:
        return False
    return (
        JAPANESE.fullmatch(line[start - 1]) is not None
        and JAPANESE.fullmatch(line[end]) is not None
    )


def mask_line(line, protect):
    """日本語文中の単独識別子を保持し、英語の単語列・更新動詞は翻訳へ残す。"""
    japanese = bool(JAPANESE.search(line))
    tokens = JAPANESE_TOKENS if japanese else TOKENS
    known = [(match.start(), match.end()) for match in tokens.finditer(line)]

    def ordinary_neighbour(match):
        return match is not None and not any(
            start <= match.start(1) and match.end(1) <= end for start, end in known)

    def replace(match):
        if match.lastgroup == 'known':
            return protect(match)
        word = match[0]
        # check:local、.dist-info等の構造を持つ識別子は英語文中でも保持する。
        if ':' in word or '_' in word or word.startswith('.'):
            return protect(match)
        if japanese and is_embedded_identifier(line, match.start(), match.end()):
            return protect(match)
        if not japanese or word.casefold() in PROSE_IDENTIFIERS:
            return word
        before = line[:match.start()].rstrip()
        after = line[match.end():].lstrip()
        # 別の日本語文が同じ行にあるだけでは、後続の英文まで保護しない。
        if not ((before and JAPANESE.fullmatch(before[-1]))
                or (after and JAPANESE.fullmatch(after[0]))):
            return word
        previous = re.search(r'([A-Za-z_][A-Za-z0-9_-]*)[ \t]+$', line[:match.start()])
        following = re.compile(r'[ \t]+([A-Za-z_][A-Za-z0-9_-]*)').match(line, match.end())
        if ordinary_neighbour(previous) or ordinary_neighbour(following):
            return word
        return protect(match)

    candidates = JAPANESE_IDENTIFIER_CANDIDATES if japanese else IDENTIFIER_CANDIDATES
    return candidates.sub(replace, line)


def parse_markdown(text):
    from markdown_it import MarkdownIt
    environment = {}
    tokens = MarkdownIt('commonmark').enable('table').parse(text, environment)
    return tokens, environment.get('references', {})


def markdown_shape(parsed):
    tokens, references = parsed
    def shapes(items):
        return [(token.type, token.markup, token.attrs, shapes(token.children or []))
                for token in items if token.type != 'text']
    return shapes(tokens), references


def markdown_segments(text, parsed=None):
    """CommonMarkが判定したコードブロックとCode spanを原文で保持する。"""
    lines = re.findall(r'[^\r\n]*(?:\r\n|\r|\n|$)', text)
    if lines and not lines[-1]:
        lines.pop()
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    ranges = [(offsets[index], offsets[index + 1]) for index, line in enumerate(lines)
              if STRUCTURED_LINE.match(line)]
    tokens, references = parsed if parsed is not None else parse_markdown(text)
    ranges.extend((offsets[start], offsets[end])
                  for reference in references.values() for start, end in [reference['map']])
    for token in tokens:
        if token.type not in {'fence', 'code_block', 'html_block', 'blockquote_open', 'table_open'}:
            continue
        start, end = token.map
        if token.type == 'fence':
            # CommonMarkは未完結フェンスをEOFで閉じるが、自動翻訳では停止する。
            closing = r'^[ \t>]*' + re.escape(token.markup[0]) + r'{' + str(len(token.markup)) + r',}[ \t]*(?:\r?\n|\r)?$'
            if end - start < 2 or not re.fullmatch(closing, lines[end - 1]):
                raise TranslationError('コードブロックが完結していません。')
        ranges.append((offsets[start], offsets[end]))

    trailer = find_trailer_block(text)
    if trailer and not any(start < len(text) and end > trailer.start(1)
                           for start, end in ranges):
        # コード範囲を優先し、Markdown本文中の例をMetadataと誤認しない。
        ranges.append((trailer.start(1), len(text)))

    def inline_segments(value):
        position = plain_start = 0
        backticks = re.compile(r'`+')
        while position < len(value):
            literal = ACTION_OR_LITERAL.match(value, position)
            if literal or value.startswith('${{', position):
                if literal is None:
                    raise TranslationError('GitHub Actionsの式が未完結または複数行のため停止しました。')
                if plain_start < position:
                    yield False, value[plain_start:position]
                yield True, literal[0]
                position = plain_start = literal.end()
                continue
            if value[position] != '`':
                position += 1
                continue
            delimiter = backticks.match(value, position)[0]
            closing = re.compile(r'(?<!`)' + re.escape(delimiter) + r'(?!`)')
            match = closing.search(value, position + len(delimiter))
            if match is None:
                raise TranslationError('Code spanが完結していません。')
            if plain_start < position:
                yield False, value[plain_start:position]
            yield True, value[position:match.end()]
            position = plain_start = match.end()
        if plain_start < len(value):
            yield False, value[plain_start:]

    position = 0
    for start, end in sorted(ranges, key=lambda span: (span[0], -span[1])):
        if end <= position:
            continue
        yield from inline_segments(text[position:start])
        # 改行は保護識別子の外へ残し、後続の本文と同じ行にしない。
        raw = text[start:end]
        suffix = re.search(r'(\r\n|\r|\n)$', raw)
        if suffix:
            yield True, raw[:suffix.start()]
            yield False, suffix[0]
        else:
            yield True, raw
        position = end
    yield from inline_segments(text[position:])


def translate_text(text, engine):
    if '\x00' in text or MARKER.search(text):
        raise TranslationError('入力にNULまたは予約した保護識別子があります。')
    tokens = {}
    rendered = {}
    structural = set()

    def protect(value, *, opaque=False):
        marker = f'ZXQ{len(tokens):04d}QXZ'
        tokens[marker] = value
        if opaque:
            structural.add(marker)
        elif target := GLOSSARY_TRANSLATIONS.get(value.casefold()):
            rendered[marker] = target
        return marker

    # PR本文全体がJSONの場合は文字列値、キー、改行をまとめて保持する。
    if text.lstrip().startswith(('{', '[')):
        try:
            json.loads(text)
        except (ValueError, RecursionError):
            pass
        else:
            return text
    parsed = parse_markdown(text)
    masked = ''.join(protect(value, opaque=True) if code else ''.join(
        mask_line(line, lambda match: protect(match[0]))
        for line in value.splitlines(keepends=True))
        for code, value in markdown_segments(text, parsed))
    result = []
    for line in masked.splitlines(keepends=True):
        # Markdownの行構造と公式原文の引用はそのまま残す。
        match = re.fullmatch(r'(\s*(?:(?:[a-z]+(?:\([^()\n]+\))?!?:[ \t]*)|(?:#{1,6}|[-*+]|[0-9]+[.)]|>) +(?:\[[ xX]\][ \t]+)?)?)(.*?)(\s*)', line)
        if match is None:
            raise TranslationError('本文の行構造を解釈できません。')
        leading, source, trailing = match.groups()
        if leading.lstrip().startswith('>'):
            result.append(line)
            continue
        if not re.search(r'[A-Za-z]', MARKER.sub('', source)):
            # 用語だけの英語見出しにもB区分を適用し、日本語の行は原文を維持する。
            original = MARKER.sub(lambda match: tokens[match[0]], source)
            target = (MARKER.sub(lambda match: rendered.get(match[0], match[0])
                                 if tokens[match[0]].casefold() == 'em dash' else match[0], source)
                      if JAPANESE.search(original) else
                      MARKER.sub(lambda match: rendered.get(match[0], match[0]), source))
            result.append(leading + target + trailing)
            continue
        command = GLOSSARY_COMMAND.fullmatch(source)
        if command and command[2] in rendered:
            result.append(leading + rendered[command[2]] + 'を' + GLOSSARY_VERBS[command[1]] + trailing)
            continue
        try:
            target = engine(source)
        except Exception as error:
            raise TranslationError('Argosによる翻訳に失敗しました。') from error
        # Fixと保護識別子だけの応答にも、既存の固定表現を適用してから検証する。
        if (isinstance(target, str) and source.startswith('Fix ') and target.startswith('Fix ')
                and target[4:].strip()):
            target = target[4:].rstrip('。') + 'を修正'
        if not isinstance(target, str):
            raise TranslationError('翻訳結果の型が不正です。')
        if not target.strip():
            raise TranslationError('翻訳結果が空です。')
        if any(char in target for char in ('\x00', '\n', '\r')):
            raise TranslationError('翻訳結果に許可されていない制御文字があります。')
        if not JAPANESE.search(target):
            raise TranslationError('翻訳対象に対する日本語の訳文がありません。')
        before_markers = MARKER.findall(source)
        after_markers = MARKER.findall(target)
        if sorted(before_markers) != sorted(after_markers):
            raise TranslationError('翻訳結果で保護表記が欠落・重複・変更されました。')
        if ([marker for marker in before_markers if marker in structural]
                != [marker for marker in after_markers if marker in structural]):
            raise TranslationError('翻訳結果でコード・リンク・構造の順序が変更されました。')
        if re.search(r'[A-Za-z]', MARKER.sub('', target)):
            raise TranslationError('一般説明に未翻訳の英語が残っています。')
        result.append(MARKER.sub(lambda match: rendered.get(match[0], tokens[match[0]]),
                                 leading + target + trailing))
    translated = MARKER.sub(lambda match: tokens[match[0]], ''.join(result))
    if translated != text and markdown_shape(parse_markdown(translated)) != markdown_shape(parsed):
        raise TranslationError('翻訳結果でMarkdownの構造が変更されました。')
    return translated


def translate_payload(original, engine):
    def field(value, location):
        try:
            return translate_text(value, engine)
        except TranslationError as error:
            # 本文・訳文・SHAを出さず、失敗した入力項目だけを診断する。
            raise TranslationError(f'{location}: {error}') from None
    return {'title': field(original['title'], 'title'),
            'body': field(original['body'], 'body'),
            'commits': [{'sha': item['sha'], 'message': field(item['message'], f'commits[{index}].message')}
                        for index, item in enumerate(original['commits'])]}
