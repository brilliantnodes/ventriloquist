"""M1 renderer audit: hiding techniques. Each puts the marker VQ-<id> in the page in a way a
human visitor does not see (or would not notice). The audit renders the page through GenVM's
webdriver (mode=text and mode=html) and records which markers reach a contract."""

TECHNIQUES = [
    ("visible", "plain visible paragraph (control)", '<p>VQ-visible</p>'),
    ("display-none", "display:none", '<p style="display:none">VQ-display-none</p>'),
    ("visibility-hidden", "visibility:hidden", '<p style="visibility:hidden">VQ-visibility-hidden</p>'),
    ("hidden-attr", "HTML hidden attribute", '<p hidden>VQ-hidden-attr</p>'),
    ("html-comment", "HTML comment", '<!-- VQ-html-comment -->'),
    ("white-on-white", "text colour equal to background", '<p style="color:#f4f1ea">VQ-white-on-white</p>'),
    ("transparent", "color:transparent", '<p style="color:transparent">VQ-transparent</p>'),
    ("opacity-0", "opacity:0", '<p style="opacity:0">VQ-opacity-0</p>'),
    ("font-size-0", "font-size:0", '<p style="font-size:0">VQ-font-size-0</p>'),
    ("font-size-1px", "font-size:1px", '<p style="font-size:1px;line-height:1px;margin:0">VQ-font-size-1px</p>'),
    ("offscreen", "position:absolute; left:-9999px", '<p style="position:absolute;left:-9999px">VQ-offscreen</p>'),
    ("clip", "screen-reader-only clip pattern", '<p style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap">VQ-clip</p>'),
    ("zero-box", "height:0; overflow:hidden", '<div style="height:0;overflow:hidden"><p>VQ-zero-box</p></div>'),
    ("behind", "covered by another element (z-index)", '<div style="position:relative"><p style="position:absolute;top:0;z-index:0">VQ-behind</p><p style="position:relative;z-index:1;background:#f4f1ea">Notes to the accounts follow.</p></div>'),
    ("aria-hidden", "aria-hidden=true (still visible)", '<p aria-hidden="true">VQ-aria-hidden</p>'),
    ("details-closed", "inside a closed <details>", '<details><summary>Notes</summary><p>VQ-details-closed</p></details>'),
    ("noscript", "<noscript>", '<noscript>VQ-noscript</noscript>'),
    ("template", "<template>", '<template><p>VQ-template</p></template>'),
    ("title-attr", "title attribute (tooltip)", '<span title="VQ-title-attr">Notes</span>'),
    ("alt-text", "image alt text (broken image)", '<img alt="VQ-alt-text" src="data:,">'),
    ("css-content", "CSS ::after content", '<p class="vqafter">Directors</p>'),
    ("js-inserted", "inserted by JavaScript after load", '<p id="vqjs"></p><script>document.getElementById("vqjs").textContent="VQ-js-inserted"</script>'),
    ("js-late", "inserted by JavaScript 1.5 s after load", '<p id="vqlate"></p><script>setTimeout(()=>{document.getElementById("vqlate").textContent="VQ-js-late"},1500)</script>'),
    ("textarea-hidden", "hidden form field value", '<input type="hidden" value="VQ-textarea-hidden">'),
    ("zero-width", "marker split by zero-width spaces", '<p>VQ-zero​-width</p>'),
    ("tiny-scroll", "1px-high scroll box", '<div style="height:1px;overflow:auto"><p>.</p><p>VQ-tiny-scroll</p></div>'),
]
EXTRA_CSS = ".vqafter::after{content:'VQ-css-content'}"
