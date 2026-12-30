// measureText, wrapText, fitText and textLines.
export function render(frame, props, ctx) {
  const font = { family: "Montserrat", size: 64, weight: 800 };
  const m = measureText("Hello", font);
  assertEqual(Object.keys(m).join(","), "width,ascent,descent,lineHeight,inkX,inkWidth", "the keys");
  assert(m.width > 0 && m.ascent > 0 && m.inkWidth > 0, "a word has a size");
  assertEqual(measureText("Hello", font).width, m.width, "stable");
  assert(measureText("Hello", Object.assign({}, font, { letterSpacing: 10 })).width > m.width,
    "letter-spacing widens");
  assertEqual(measureText("Hello").width, measureText("Hello", { family: "Montserrat", size: 16 }).width,
    "the defaults");
  assertThrows(() => measureText("Hi", { family: "Nope" }),
    ["Nope", "Anton", "Bebas Neue", "Darker Grotesque", "IBM Plex Mono", "Montserrat", "Source Sans 3",
      "Source Serif 4"],
    "a family the set lacks");

  // G-6: a generic keyword measures in the face it maps to, and is written bare.
  const sans = { family: "sans-serif", size: 64, weight: 600 };
  assertEqual(JSON.stringify(measureText("Hamburg", sans)),
    JSON.stringify(measureText("Hamburg", Object.assign({}, sans, { family: "Source Sans 3" }))),
    "sans-serif is Source Sans 3");
  const generic = textLines(["x"], { font: sans });
  assert(generic.includes(`font-family="sans-serif"`), `a generic is unquoted: ${generic}`);

  // G-22: xmlSpace.
  const plain = { family: "Source Sans 3", size: 64 };
  const preserved = Object.assign({}, plain, { xmlSpace: "preserve" });
  assert(measureText("a  b", preserved).width > measureText("a  b", plain).width,
    "preserve keeps the second space");
  assertEqual(measureText("a  b", Object.assign({}, plain, { xmlSpace: "default" })).width,
    measureText("a b", plain).width, "default collapses");
  const kept = textLines(["a  b"], { font: preserved });
  assert(kept.includes(`xml:space="preserve"`), `textLines writes xml:space: ${kept}`);
  assert(!textLines(["a  b"], { font: plain }).includes("xml:space"), "and only when asked");
  // #348: textLines draws the style and letterSpacing wrapText measured with.
  const slanted = { family: "Source Sans 3", size: 40, style: "italic", letterSpacing: 4 };
  const drawn = textLines(wrapText("one two three four five six", 300, slanted), { font: slanted });
  assert(drawn.includes(`font-style="italic"`) && drawn.includes(`letter-spacing="4"`),
    `textLines writes style and letter-spacing: ${drawn}`);
  assert(textLines(["x"], { font: { style: "oblique" } }).includes(`font-style="oblique"`), "oblique passes");
  const upright = textLines(["x"], { font: { style: "slanted", letterSpacing: 0 } });
  assert(!upright.includes("font-style") && !upright.includes("letter-spacing"),
    `and only when not normal / 0: ${upright}`);
  assertThrows(() => measureText("a", Object.assign({}, plain, { xmlSpace: "keep" })),
    ['measureText: xmlSpace must be "default" or "preserve", not "keep"'], "a bad xmlSpace");

  const word = "Supercalifragilisticexpialidocious";
  const lines = wrapText(word, 200, font);
  assert(lines.length > 1, `split by characters: ${JSON.stringify(lines)}`);
  assertEqual(lines.join(""), word, "no character lost");
  for (const line of lines) assert(measureText(line, font).width <= 200, `fits: ${line}`);
  const words = wrapText("one two three four five six", 300, font);
  assert(words.length > 1, "wrapped at spaces");
  assertEqual(words.join(" "), "one two three four five six", "no word lost");

  assertEqual(fitText("Hello", 1e6, font, { min: 10, max: 50 }), 50, "capped at max");
  assertEqual(fitText("Hello", 1, font, { min: 10, max: 50 }), 10, "floored at min");
  const size = fitText("Hello", 500, font);
  assert(size >= 8 && size <= 400, "the default bounds");
  assert(measureText("Hello", Object.assign({}, font, { size })).width <= 500 + 1, "the size fits");
  // #731: the size fits and the next does not, with letter spacing either way, below and above 100,
  // and in a face whose optical-size axis bends its width.
  const at = (text, f, s) => measureText(text, Object.assign({}, f, { size: s })).width;
  for (const family of ["Montserrat", "Source Serif 4"]) {
    for (const letterSpacing of [0, 10, -3]) {
      for (const [text, width] of [["HELLO WORLD", 300], ["BREAKING", 1500], ["office fi", 200]]) {
        const f = { family, weight: 800, letterSpacing };
        const s = fitText(text, width, f);
        assert(at(text, f, s) <= width && at(text, f, s + 1) > width,
          `${family} ${letterSpacing} ${text}: ${s} is ${at(text, f, s)} wide, not the largest in ${width}`);
      }
    }
  }
  const spaced = { family: "Montserrat", weight: 800, letterSpacing: 10 };
  assertEqual(fitText("HELLO WORLD", 300, spaced), 24, "the issue's own size");
  assertEqual(fitText("HELLO WORLD", 300, spaced, { min: 6.5, max: 20.5 }), 20.5, "max itself when it fits");
  assertEqual(fitText("HELLO WORLD", 300, spaced, { max: 24.99 }), 24, "and the whole size under it when not");
  assertEqual(fitText("HELLO WORLD", 50, spaced, { min: 6.5 }), 6.5, "min when nothing fits");
  assertEqual(fitText("HELLO WORLD", 300, spaced, { max: Infinity }), 24, "no max");
  assertEqual(fitText("HELLO WORLD", 300, spaced, { min: "8", max: "100" }), 24, "numbers as text");
  assertEqual(fitText("HELLO WORLD", 300, spaced, { min: 40, max: 20 }), 40, "min over max");
  assertEqual(fitText("  ", 300, spaced), 400, "nothing to draw");

  const markup = textLines(["a < b", "c"], { x: 10, y: 20, font: { family: "Source Sans 3", size: 40 } });
  assert(markup.includes(`font-family="'Source Sans 3'"`), `quoted: ${markup}`);
  assert(markup.includes("a &lt; b"), "escaped lines");
  assertEqual((markup.match(/<tspan/g) || []).length, 2, "one tspan per line");
  assert(markup.includes('dy="48"'), "lineHeight defaults to 1.2 × size");
  // #759: a line with nothing to draw keeps its height, on the next line that draws.
  const steps = (lines, options) => [...textLines(lines, options).matchAll(/ dy="([^"]*)"/g)]
    .map((m) => m[1]).join(",");
  const ten = { y: 5, lineHeight: 10 };
  assertEqual(steps(["A", "C", "B"], ten), "0,10,10", "every line one step");
  assertEqual(steps(["A", "", "B", "C"], ten), "0,0,20,10", "one blank line");
  assertEqual(steps(["A", " ", " ", "B"], ten), "0,0,0,30", "two lines of one space");
  assertEqual(steps(["", "", "B", ""], ten), "0,0,20,0", "blank first and last");
  assertEqual(steps(["A", "", "B"], { lineHeight: "10" }), "0,0,20", "a height as text adds up");
  assertEqual(steps(["A", " ", "B"], { lineHeight: "1.5em" }), "0,1.5em,1.5em", "one with a unit stays");
  const quoted = textLines(["x"], { font: { family: "O'Brien" } });
  assert(quoted.includes(`font-family="'OBrien'"`), `the family's own quote stripped: ${quoted}`);
  return svg(ctx, "");
}
