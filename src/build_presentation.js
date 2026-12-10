// Builds the Airline Network Analysis presentation (.pptx) with pptxgenjs.
const pptxgen = require("pptxgenjs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require("/root/.claude/skills/synced/0026bd39-3a5c-4c94-b28a-ebb748c520f4_4b639b62-bc3a-4326-8892-3bcb6a19fdd4/pptx/scripts/apply_theme.js");

const FIG = "/home/claude/fig";
const THEME = {
  name: "Night Runway",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2230", lt1: "FFFFFF", dk2: "0E2240", lt2: "EEF2F7",
    accent1: "F28C28", // runway amber
    accent2: "2A9D8F", // teal
    accent3: "D62828", // late red
    accent4: "1F77B4", // West blue
    accent5: "2CA02C", // Midwest green
    accent6: "6B7A8F", // slate
    hlink: "1F77B4", folHlink: "6B7A8F",
  },
};
const HEX = THEME.colors;

async function icon(Comp, color, size = 256) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: "#" + color, size: String(size) }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}

(async () => {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
  pres.author = "Faizan Mahdi";
  pres.title = "Airline Network and Delay Analysis";
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  const C = pres.SchemeColor;

  // ---------- layouts ----------
  pres.defineSlideMaster({
    title: "DARK",
    background: { color: HEX.dk2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 1.4, fontFace: THEME.headFontFace, fontSize: 36, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 3.05, w: 8.8, h: 2.2, fontSize: 16, color: C.background2, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "CONTENT",
    background: { color: HEX.lt1 },
    margin: [0.5, 0.5, 0.5, 0.5],
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.28, w: 9.0, h: 0.75, fontFace: THEME.headFontFace, fontSize: 24, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
      { text: { text: "Airline Network Analysis  |  BSCS-VII-B  |  Big Data Analytics (CS323)", options: { x: 0.5, y: 5.25, w: 7.5, h: 0.25, fontSize: 9, color: C.accent6, margin: 0 } } },
    ],
    slideNumber: { x: 9.0, y: 5.25, w: 0.5, h: 0.25, fontSize: 9, color: HEX.accent6, align: "right" },
  });

  const content = (section, title) => {
    const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
    s.addText(title, { placeholder: "title" });
    return s;
  };
  // A card: light tinted rounded rectangle.
  const card = (s, x, y, w, h, name, fill = HEX.lt2) =>
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: name });
  const iconCircle = async (s, Comp, x, y, d, bg, name) => {
    s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: bg }, line: { color: bg }, objectName: name + " circle" });
    s.addImage({ data: await icon(Comp, HEX.lt1), x: x + d * 0.22, y: y + d * 0.22, w: d * 0.56, h: d * 0.56, objectName: name + " icon" });
  };
  const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", legendFontFace: "+mn-lt" };
  const quietAxes = () => ({
    catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent6, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10,
    valGridLine: { color: "DDE3EA", size: 0.5 }, catGridLine: { style: "none" }, dataLabelFontSize: 11, dataLabelColor: HEX.dk1,
  });

  // ---------- 1. Title ----------
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Introduction" });
  s.addText("Airline Network and Delay Analysis", { placeholder: "title" });
  s.addText([
    { text: "Graph algorithms in Apache Spark and Neo4j on 5.8 million US flights (2015)", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Faizan Mahdi (231594)  |  BSCS-VII-B", options: { breakLine: true, fontSize: 14, color: C.accent1, bold: true } },
    { text: "Big Data Analytics (CS323)  |  Mr. Muhammad Zulfiqar Khan  |  Air University, Islamabad", options: { fontSize: 12 } },
  ], { placeholder: "body" });
  s.addImage({ data: await icon(fa.FaPlaneDeparture, HEX.accent1), x: 0.6, y: 0.6, w: 0.75, h: 0.75, objectName: "plane icon" });
  s.addNotes("Introduce the project: we treated the US flight network as a graph and used Spark and Neo4j to find key airports, communities, how delays spread, and whether graph features help predict delays.");

  // ---------- 2. Questions ----------
  s = content("Introduction", "Four questions about the US flight network");
  const qs = [
    [fa.FaStar, "Which airports matter most?", "PageRank, degree and shortest paths", HEX.accent1],
    [fa.FaProjectDiagram, "Which airports group together?", "Label propagation and Louvain communities", HEX.accent2],
    [fa.FaClock, "How do delays spread?", "Aircraft rotations, delay causes, airport pairs", HEX.accent3],
    [fa.FaBrain, "Can graph features predict delays?", "Spark MLlib, with and without graph features", HEX.accent4],
  ];
  for (let i = 0; i < 4; i++) {
    const x = 0.5 + (i % 2) * 4.6, y = 1.3 + Math.floor(i / 2) * 1.75;
    card(s, x, y, 4.4, 1.5, `question ${i + 1} card`);
    await iconCircle(s, qs[i][0], x + 0.3, y + 0.35, 0.8, qs[i][3], `question ${i + 1}`);
    s.addText(qs[i][1], { x: x + 1.3, y: y + 0.3, w: 2.95, h: 0.5, fontSize: 16, bold: true, color: C.text2, margin: 0, valign: "middle", isTextBox: true });
    s.addText(qs[i][2], { x: x + 1.3, y: y + 0.8, w: 2.95, h: 0.45, fontSize: 13, color: C.accent6, margin: 0, valign: "top", isTextBox: true });
  }
  s.addText("Plus: the same graph analysis in Spark GraphFrames and Neo4j GDS, compared for results and speed.", { x: 0.5, y: 4.85, w: 9, h: 0.3, fontSize: 12, italic: true, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes("These four questions shape the talk. The fifth objective is the engine comparison at the end.");

  // ---------- 3. Data ----------
  s = content("Introduction", "5.8 million flights became a graph of 322 airports");
  const stats = [["5.8M", "flights in 2015", "5,819,079 records, 592 MB CSV"], ["322", "airports (vertices)", "14 airlines"], ["4,693", "routes (edges)", "flight count, distance, delays"], ["19.2%", "arrived 15+ min late", "1,003,360 of 5,231,130"]];
  stats.forEach((st, i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.3, 2.1, 2.1, `stat ${i + 1} card`);
    s.addText(st[0], { x: x + 0.15, y: 1.45, w: 1.8, h: 0.85, fontSize: 36, bold: true, color: i === 3 ? C.accent3 : C.accent1, fontFace: THEME.headFontFace, margin: 0, align: "left", valign: "middle", isTextBox: true });
    s.addText(st[1], { x: x + 0.15, y: 2.3, w: 1.8, h: 0.4, fontSize: 14, bold: true, color: C.text2, margin: 0, isTextBox: true });
    s.addText(st[2], { x: x + 0.15, y: 2.7, w: 1.8, h: 0.55, fontSize: 11, color: C.accent6, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText([
    { text: "Data: ", options: { bold: true } },
    { text: "2015 Flight Delays and Cancellations (US DOT, via Kaggle).", options: { breakLine: true } },
    { text: "Cleaning: ", options: { bold: true } },
    { text: "October 2015 (486,165 rows) was dropped because its airports use numeric IDs; 5,332,914 flights kept. Late = arrival delay of 15+ minutes." },
  ], { x: 0.5, y: 3.7, w: 9, h: 1.1, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  s.addNotes("The dataset is the public 2015 US DOT on-time data. October was dropped because airports are numeric IDs in that month only.");

  // ---------- 4. Pipeline ----------
  s = content("Introduction", "One Spark pipeline feeds every analysis");
  const steps = [["flights.csv", "592 MB raw"], ["Parquet", "pyarrow, 125 s"], ["Clean in Spark", "21 s, by month"], ["Route graph", "GraphFrames"]];
  steps.forEach((st, i) => {
    const x = 0.5 + i * 2.35;
    const fill = i === 3 ? HEX.accent1 : HEX.lt2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.35, w: 1.9, h: 0.95, rectRadius: 0.08, fill: { color: fill }, line: { color: fill }, objectName: `pipeline step ${i + 1}` });
    s.addText([{ text: st[0], options: { bold: true, fontSize: 15, breakLine: true } }, { text: st[1], options: { fontSize: 11 } }], { x, y: 1.35, w: 1.9, h: 0.95, align: "center", valign: "middle", color: i === 3 ? C.background1 : C.text2, margin: 0.05, isTextBox: true });
    if (i < 3) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + 1.98, y: 1.67, w: 0.3, h: 0.3, fill: { color: HEX.accent6 }, line: { color: HEX.accent6 }, objectName: `pipeline arrow ${i + 1}` });
  });
  const branches = [["Graph analytics", "PageRank, paths, communities, delay spread", fa.FaProjectDiagram, HEX.accent2], ["MLlib prediction", "3 models, with and without graph features", fa.FaBrain, HEX.accent4], ["Neo4j GDS", "Same algorithms, compared for results and speed", fa.FaDatabase, HEX.accent3]];
  for (let i = 0; i < 3; i++) {
    const x = 0.5 + i * 3.1;
    card(s, x, 2.75, 2.85, 1.55, `branch ${i + 1} card`);
    await iconCircle(s, branches[i][2], x + 0.2, 2.95, 0.6, branches[i][3], `branch ${i + 1}`);
    s.addText(branches[i][0], { x: x + 0.95, y: 2.95, w: 1.8, h: 0.6, fontSize: 15, bold: true, color: C.text2, margin: 0, valign: "middle", isTextBox: true });
    s.addText(branches[i][1], { x: x + 0.2, y: 3.65, w: 2.5, h: 0.55, fontSize: 12, color: C.accent6, margin: 0, valign: "top", isTextBox: true });
  }
  s.addText("Spark 3.5.3 in local mode (4 cores) in a Linux workspace; Neo4j 2026.11.0 with GDS on Windows; each script finishes in under 3 minutes.", { x: 0.5, y: 4.55, w: 9, h: 0.45, fontSize: 12, italic: true, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes("Spark cleans the data once into Parquet. The route graph is built once in GraphFrames and feeds three branches: graph analytics, MLlib prediction, and the Neo4j comparison.");

  // ---------- 5. Network map ----------
  pres.addSection({ title: "The network" });
  s = content("The network", "Hub-and-spoke: every airport is within 3 flights of a hub");
  s.addImage({ path: `${FIG}/network_map.png`, x: 0.4, y: 1.1, w: 6.1, h: 3.43, objectName: "network map", altText: "US airports sized by PageRank and coloured by Louvain community, with the busiest routes" });
  const facts = [["14.6", "average routes per airport, but the median is just 4"], ["118", "airports have 2 or fewer routes"], ["3", "flights at most from any airport to ATL, ORD, DFW or DEN"]];
  facts.forEach((f, i) => {
    const y = 1.15 + i * 1.12;
    s.addText(f[0], { x: 6.75, y, w: 2.75, h: 0.5, fontSize: 28, bold: true, color: C.accent1, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
    s.addText(f[1], { x: 6.75, y: y + 0.5, w: 2.75, h: 0.55, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText([
    { text: "Lower 48 states shown; routes with 2,500+ flights drawn. Interactive version: " },
    { text: "fazi5.github.io/airline-network-analysis", options: { hyperlink: { url: "https://fazi5.github.io/airline-network-analysis/" }, color: C.accent4 } },
  ], { x: 0.5, y: 4.65, w: 9, h: 0.3, fontSize: 10, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes("The graph is sparse (density 0.045) and one connected component. Most airports are small spokes; a few hubs carry the network.");

  // ---------- 6. PageRank ----------
  s = content("The network", "ATL, ORD and DFW are the most central airports");
  const pr = [["ATL", 12.14], ["ORD", 11.46], ["DFW", 11.29], ["DEN", 9.63], ["MSP", 8.25], ["IAH", 7.5], ["DTW", 7.37], ["SLC", 6.69], ["SFO", 5.23], ["LAX", 4.8]];
  s.addChart(pres.charts.BAR, [{ name: "PageRank", labels: pr.map((p) => p[0]).reverse(), values: pr.map((p) => p[1]).reverse() }], {
    x: 0.4, y: 1.1, w: 5.6, h: 3.9, barDir: "bar", chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    showLegend: false, showTitle: true, title: "PageRank, top 10 airports (GraphFrames)", titleFontSize: 12, titleColor: HEX.dk1, valAxisHidden: true, barGapWidthPct: 40, ...quietAxes(), ...chartText, objectName: "pagerank chart",
  });
  card(s, 6.3, 1.2, 3.2, 3.7, "pagerank insight card");
  s.addText([
    { text: "Rank is not traffic", options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "LAX has the 5th-most departures but ranks 10th: it links to fewer airports than the connecting hubs.", options: { breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "MSP and DTW rank above busier airports because many small airports connect through them.", options: { breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "ATL: 169 routes in, 346,836 departures, 1,791 triangles.", options: { italic: true, color: C.accent6 } },
  ], { x: 6.5, y: 1.4, w: 2.8, h: 3.3, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("PageRank: 20 iterations, reset probability 0.15. The top 10 are the major airline hubs.");

  // ---------- 7. Communities ----------
  s = content("The network", "Louvain finds four regional communities");
  const comms = [["West", "101 airports", "DEN, SLC, SFO, LAX, PHX, SEA", HEX.accent4], ["East and Southeast", "94 airports", "ATL, EWR, MCO, LGA, JFK, CLT", HEX.accent3], ["Midwest", "73 airports", "ORD, MSP, DTW, CVG, MKE, OMA", HEX.accent5], ["South-Central", "54 airports", "DFW, IAH, DAL, HOU, STL, AUS", HEX.accent1]];
  comms.forEach((c, i) => {
    const x = 0.5 + i * 2.3;
    card(s, x, 1.25, 2.1, 2.25, `community ${c[0]} card`);
    s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.45, w: 0.45, h: 0.45, fill: { color: c[3] }, line: { color: c[3] }, objectName: `community ${c[0]} dot` });
    s.addText(c[0], { x: x + 0.2, y: 2.0, w: 1.8, h: 0.55, fontSize: 15, bold: true, color: C.text2, margin: 0, valign: "top", isTextBox: true });
    s.addText(c[1], { x: x + 0.2, y: 2.55, w: 1.8, h: 0.3, fontSize: 13, color: C.text1, margin: 0, isTextBox: true });
    s.addText(c[2], { x: x + 0.2, y: 2.85, w: 1.8, h: 0.55, fontSize: 11, color: C.accent6, margin: 0, valign: "top", isTextBox: true });
  });
  s.addText([
    { text: "Modularity 0.278", options: { bold: true, color: C.accent2 } },
    { text: " with weighted Louvain (networkx), and the same 4 groups in Neo4j.", options: { breakLine: true } },
    { text: "Label propagation", options: { bold: true, color: C.accent3 } },
    { text: " found only 1 community: nearly every airport is 1-2 hops from a hub, so one label spreads everywhere. On a 2-routes-per-airport backbone it found 41 groups (modularity -0.015)." },
  ], { x: 0.5, y: 3.75, w: 9, h: 1.2, fontSize: 14, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 6, isTextBox: true });
  s.addNotes("Communities follow geography and airline hubs. Label propagation fails on this dense hub network, which is itself a useful finding.");

  // ---------- 8. Rotation spread ----------
  pres.addSection({ title: "Delays" });
  s = content("Delays", "Delays spread by aircraft: late planes leave late again");
  s.addChart(pres.charts.BAR, [{ name: "Next departure late", labels: ["Previous flight on time", "Previous flight 15+ min late"], values: [10.4, 72.8] }], {
    x: 0.4, y: 1.1, w: 5.2, h: 3.9, barDir: "col", chartColors: [HEX.accent6, HEX.accent3], invertedColors: [HEX.accent6, HEX.accent3], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"',
    showLegend: false, showTitle: true, title: "Share of next departures 15+ min late, same aircraft", titleFontSize: 12, titleColor: HEX.dk1, valAxisMaxVal: 100, valAxisLabelFormatCode: '0"%"', barGapWidthPct: 60, ...quietAxes(), ...chartText, objectName: "rotation chart",
  });
  s.addText("71.3%", { x: 6.0, y: 1.2, w: 3.5, h: 0.8, fontSize: 44, bold: true, color: C.accent3, fontFace: THEME.headFontFace, margin: 0, isTextBox: true });
  s.addText("of inbound delay minutes are carried into the aircraft's next departure", { x: 6.0, y: 2.0, w: 3.5, h: 0.6, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  card(s, 6.0, 2.85, 3.5, 2.05, "hub absorb card");
  s.addText([
    { text: "Hubs absorb delay better", options: { bold: true, fontSize: 14, color: C.text2, breakLine: true } },
    { text: "Late inbound aircraft that leave late again:", options: { fontSize: 11, color: C.accent6, breakLine: true } },
    { text: "PBI 88.9%  |  TPA 86.8%  |  OAK 85.9%", options: { breakLine: true } },
    { text: "DFW 59.9%  |  MSP 57.5%  |  HNL 41.0%" },
  ], { x: 6.2, y: 3.0, w: 3.15, h: 1.8, fontSize: 13, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true });
  s.addNotes("3,946,864 same-day aircraft connections. Correlation between inbound arrival delay and next departure delay is 0.597. Hubs can swap aircraft and plan longer turnarounds.");

  // ---------- 9. Causes ----------
  s = content("Delays", "Late-arriving aircraft is the biggest cause of delay");
  const causes = [["Late aircraft", 39.4], ["Airline", 32.9], ["Air system", 22.3], ["Weather", 5.3], ["Security", 0.1]];
  s.addChart(pres.charts.BAR, [{ name: "Share", labels: causes.map((c) => c[0]).reverse(), values: causes.map((c) => c[1]).reverse() }], {
    x: 0.4, y: 1.1, w: 5.4, h: 3.6, barDir: "bar", chartColors: [HEX.accent6, HEX.accent6, HEX.accent6, HEX.accent6, HEX.accent3], invertedColors: [HEX.accent6, HEX.accent6, HEX.accent6, HEX.accent6, HEX.accent3], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.0"%"',
    showLegend: false, showTitle: true, title: "Share of delay minutes, 40 busiest airports", titleFontSize: 12, titleColor: HEX.dk1, valAxisHidden: true, barGapWidthPct: 40, ...quietAxes(), ...chartText, objectName: "causes chart",
  });
  card(s, 6.1, 1.2, 3.4, 3.5, "airport pair card");
  await iconCircle(s, fa.FaExchangeAlt, 6.3, 1.4, 0.6, HEX.accent2, "airport pairs");
  s.addText("Airport to airport, the signal is weak", { x: 7.05, y: 1.4, w: 2.35, h: 0.6, fontSize: 14, bold: true, color: C.text2, margin: 0, valign: "middle", isTextBox: true });
  s.addText([
    { text: "Excess delay at one airport vs another airport 2 hours later, with the national average removed (1,560 pairs):", options: { breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Direct route: +0.001", options: { bold: true, breakLine: true } },
    { text: "No direct route: -0.031", options: { bold: true, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Delay travels with aircraft, not between airports.", options: { italic: true, color: C.accent6 } },
  ], { x: 6.3, y: 2.15, w: 3.05, h: 2.45, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Cause codes are reported by airlines for late arrivals. All delay-spread results show association, not proven cause.");

  // ---------- 10. Prediction ----------
  pres.addSection({ title: "Prediction" });
  s = content("Prediction", "Graph features add a small, steady gain to tree models");
  s.addChart(pres.charts.BAR, [
    { name: "Flight features", labels: ["Logistic regression", "Random forest", "Gradient-boosted trees"], values: [0.643, 0.655, 0.648] },
    { name: "+ graph features", labels: ["Logistic regression", "Random forest", "Gradient-boosted trees"], values: [0.643, 0.66, 0.656] },
  ], {
    x: 0.4, y: 1.1, w: 5.7, h: 3.9, barDir: "col", chartColors: [HEX.accent6, HEX.accent2], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000",
    showLegend: true, legendPos: "b", legendFontSize: 11, legendColor: HEX.dk1, showTitle: true, title: "AUC-ROC on Sep, Nov, Dec 2015 (test months)", titleFontSize: 12, titleColor: HEX.dk1, valAxisMinVal: 0.6, valAxisMaxVal: 0.68, valAxisLabelFormatCode: "0.00", barGapWidthPct: 60, dataLabelFontSize: 10, ...quietAxes(), ...chartText, objectName: "model chart",
  });
  card(s, 6.4, 1.2, 3.1, 3.7, "model setup card");
  s.addText([
    { text: "Best: random forest + graph", options: { bold: true, fontSize: 14, color: C.text2, breakLine: true } },
    { text: "AUC 0.660, recall 0.502, F1 0.340", options: { color: C.accent2, bold: true, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Train Jan-Aug, test Sep-Dec (time split)", options: { bullet: true, breakLine: true } },
    { text: "Features: hour, month, airline, distance, previous-day airport delay", options: { bullet: true, breakLine: true } },
    { text: "Graph: PageRank, degree, triangles, community", options: { bullet: true, breakLine: true } },
    { text: "Top feature: departure hour (0.39)", options: { bullet: true } },
  ], { x: 6.55, y: 1.35, w: 2.85, h: 3.45, fontSize: 12, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 3, isTextBox: true });
  s.addNotes("Models are modest because most delay comes from same-day events. The inbound aircraft's delay would be the strongest feature for a model run shortly before departure.");

  // ---------- 11. Spark vs Neo4j ----------
  pres.addSection({ title: "Engines" });
  s = content("Engines", "Spark and Neo4j agree; Neo4j is 6-23x faster here");
  const checks = ["PageRank ranking identical (Spearman 1.000, top 20 match)", "Shortest paths identical for all airports", "Triangle counts identical for all 322 airports", "Louvain: same 4 communities, modularity 0.278", "Label propagation: 1 community in both"];
  const ck = await icon(fa.FaCheckCircle, HEX.accent2);
  checks.forEach((t, i) => {
    const y = 1.3 + i * 0.62;
    s.addImage({ data: ck, x: 0.5, y: y + 0.04, w: 0.3, h: 0.3, objectName: `check ${i + 1}` });
    s.addText(t, { x: 0.95, y, w: 3.4, h: 0.5, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  const algos = ["PageRank", "Shortest paths", "Label propagation", "Triangle count", "Connected comp."];
  s.addChart(pres.charts.BAR, [
    { name: "Spark GraphFrames", labels: algos, values: [1.82, 1.4, 1.16, 1.59, 0.61] },
    { name: "Neo4j GDS", labels: algos, values: [0.157, 0.247, 0.169, 0.07, 0.082] },
  ], {
    x: 4.5, y: 1.1, w: 5.1, h: 3.35, barDir: "bar", chartColors: [HEX.accent1, HEX.accent4], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0.00" s"',
    showLegend: true, legendPos: "b", legendFontSize: 11, legendColor: HEX.dk1, showTitle: true, title: "Median seconds per run, all 322 airports", titleFontSize: 12, titleColor: HEX.dk1, valAxisHidden: true, valAxisMaxVal: 2.3, barGapWidthPct: 40, dataLabelFontSize: 10, ...quietAxes(), ...chartText, objectName: "engine chart",
  });
  s.addText("Spark's times barely change from 50 to 322 airports: on a small graph its job overhead dominates. Neo4j has Louvain built in (0.85 s); GraphFrames has none.", { x: 0.5, y: 4.62, w: 9, h: 0.5, fontSize: 11, italic: true, color: C.accent6, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Neo4j 2026.11.0 with Graph Data Science 2026.11.0 on Windows. Each algorithm ran 3 times; median kept. Loading the graph into memory: Spark 3.92 s, Neo4j 0.97 s. Spark wins on the 5.8M-row pipeline around the graph and on graphs too big for one machine.");

  // ---------- 12. Challenges ----------
  pres.addSection({ title: "Wrap-up" });
  s = content("Wrap-up", "Five problems we hit, and how we fixed them");
  const rows = [
    ["Problem", "Fix"],
    ["3-minute limit per command; Spark CSV reader timed out", "Converted CSV to Parquet once with pyarrow; one short script per stage"],
    ["Spark wrote slowly to the shared Windows folder", "Kept Spark's working data on the workspace disk"],
    ["GraphFrames jar blocked from download", "Downloaded it in a browser, loaded it from the project folder"],
    ["Label propagation gave one community", "Backbone graph, plus weighted Louvain"],
    ["Neo4j stopped 2 minutes after every start", "PC ran out of memory for threads; heap cut to 512 MB, page cache to 128 MB"],
  ];
  s.addTable(rows.map((r, i) => r.map((t) => ({ text: t, options: i === 0 ? { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 } } : { color: HEX.dk1, fill: { color: i % 2 ? HEX.lt2 : HEX.lt1 } } }))), {
    x: 0.5, y: 1.2, w: 9, colW: [4.3, 4.7], fontSize: 13, fontFace: THEME.bodyFontFace, border: { type: "solid", pt: 0.5, color: "D5DCE4" }, margin: [0.06, 0.1, 0.06, 0.1], valign: "middle", rowH: 0.55, objectName: "challenges table",
  });
  s.addNotes("These were real engineering problems during the build; each fix is in the code and README.");

  // ---------- 13. Conclusion ----------
  s = pres.addSlide({ masterName: "DARK", sectionTitle: "Wrap-up" });
  s.addText("What we learned", { placeholder: "title" });
  s.addText([
    { text: "Hubs ATL, ORD and DFW anchor a hub-and-spoke network of 4 regional communities", options: { bullet: true, breakLine: true } },
    { text: "Delay travels with aircraft: 72.8% of late arrivals lead to a late next departure", options: { bullet: true, breakLine: true } },
    { text: "Graph features gave a small gain in prediction (best AUC 0.660)", options: { bullet: true, breakLine: true } },
    { text: "Spark and Neo4j agree on every result; Neo4j is faster on small graphs", options: { bullet: true, breakLine: true } },
    { text: "Next: recover October, add inbound-aircraft delay, test a larger graph", options: { bullet: true, color: C.accent1 } },
  ], { placeholder: "body", fontSize: 15, paraSpaceAfter: 6 });
  s.addImage({ data: await icon(fa.FaPlaneArrival, HEX.accent1), x: 0.6, y: 0.6, w: 0.75, h: 0.75, objectName: "plane arrival icon" });
  s.addText([
    { text: "Live map and results:  ", options: { color: C.background2 } },
    { text: "fazi5.github.io/airline-network-analysis", options: { hyperlink: { url: "https://fazi5.github.io/airline-network-analysis/" }, color: C.accent1, bold: true, breakLine: true } },
    { text: "Code:  ", options: { color: C.background2 } },
    { text: "github.com/Fazi5/airline-network-analysis", options: { hyperlink: { url: "https://github.com/Fazi5/airline-network-analysis" }, color: C.accent1, bold: true } },
  ], { x: 2.0, y: 0.6, w: 7.4, h: 0.75, fontSize: 13, align: "right", valign: "middle", margin: 0, isTextBox: true, objectName: "project links" });
  s.addNotes("Close with the four answers and the next steps. Then take questions; open the live map at https://fazi5.github.io/airline-network-analysis/ for a demo (offline copy: output/airline_network_map.html).");

  await pres.writeFile({ fileName: "Airline_Network_Analysis_Presentation.pptx" });
  await applyTheme("Airline_Network_Analysis_Presentation.pptx", THEME);
  console.log("written");
})();
