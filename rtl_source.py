"""Prepare temporary Verilog copies for the P4–P7 compilers and source checks."""
import codecs
import re


# Match quoted strings and escaped identifiers before looking for comment markers.
# For example, "http://example" and \name/*part are both Verilog tokens.
_LITERAL = r'"(?:[^"\\\n]|\\.)*"|\\\S+'
_TOKEN = re.compile(_LITERAL + r'|//[^\n]*|/\*.*?(?:\*/|\Z)', re.DOTALL | re.ASCII)
_TESTBENCH = re.compile(r'(^tb[_.]|_tb(?:_|\.)|^testbench|^mips_txt)', re.I)
_FORBIDDEN = re.compile(r'\$(finish|stop|fatal|fopen|system)\b')
_EXTERNAL_MEMORY = re.compile(r'\$(display|write|monitor|strobe|readmemh|readmemb)\b')


def _decode(raw):
    if raw.startswith((codecs.BOM_UTF32_LE, codecs.BOM_UTF32_BE)):
        return raw.decode("utf-32")
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode("utf-16")
    if raw.startswith(codecs.BOM_UTF8):
        raw = raw[len(codecs.BOM_UTF8):]
    for encoding in ("utf-8", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    # Mixed legacy encodings are harmless inside comments. Keep undecodable bytes
    # identifiable until comments are gone, then require valid UTF-8 for the RTL.
    return raw.decode("utf-8", errors="surrogateescape")


def normalize_rtl_copy(path):
    """Only call on a staged copy. Keep tokens separated and diagnostics on the same lines."""
    raw = path.read_bytes()
    text = _decode(raw).replace("\r\n", "\n").replace("\r", "\n")

    def replace_comment(match):
        token = match.group()
        if not token.startswith("/"):
            return token
        if token.startswith("/*") and (len(token) < 4 or not token.endswith("*/")):
            line = text.count("\n", 0, match.start()) + 1
            raise ValueError(f"{path.name}:{line} 块注释缺少 */")
        # Even valid UTF-8 can exceed the WASM preprocessor's line buffer.
        return " " + "\n" * token.count("\n")

    cleaned = _TOKEN.sub(replace_comment, text)
    try:
        encoded = cleaned.encode("utf-8")
    except UnicodeEncodeError as exc:
        line = cleaned.count("\n", 0, exc.start) + 1
        raise ValueError(f"{path.name}:{line} 注释外有无法解码的字节，请检查源码编码") from exc
    if encoded != raw:
        path.write_bytes(encoded)
    return cleaned


def prepare_rtl_units(directory, stage):
    """Normalize .v and included .vh files before either WASM or native compilation."""
    units = []
    top_count = 0
    for path in directory.rglob("*"):
        suffix = path.suffix.lower()
        if suffix not in (".v", ".vh") or not path.is_file():
            continue
        if suffix == ".v" and _TESTBENCH.search(path.name):
            continue
        text = normalize_rtl_copy(path)
        if suffix == ".vh":
            continue
        code = re.sub(_LITERAL, " ", text, flags=re.DOTALL | re.ASCII)
        bad = _FORBIDDEN.search(code)
        if stage in ("P6", "P7"):
            bad = bad or _EXTERNAL_MEMORY.search(code)
        if bad:
            hint = "请仅提交 CPU RTL，移除打印和内部存储器" if stage in ("P6", "P7") else "日志和 IM 读取可以保留"
            raise ValueError(f"{path.name} 含不允许的仿真任务 {bad.group()}；{stage} {hint}")
        top_count += len(re.findall(r"\bmodule\s+mips\b", code))
        units.append(path)
    if not units:
        raise ValueError("没有找到 RTL .v 文件")
    if top_count != 1:
        raise ValueError("必须且只能有一个顶层 module mips；不要把多个题的工程一起提交")
    return units
