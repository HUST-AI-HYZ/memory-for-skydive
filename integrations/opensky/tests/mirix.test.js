const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const root = path.resolve(
  process.env.OPENSKY_SRC || path.join(__dirname, "../.local/opensky"),
);
const {
  route,
  terms,
  merge,
  excerpt,
  blankSecrets,
  bestThatFit,
  render,
  spread,
  connect,
  settings,
} = require(
  path.join(root, "app/headless/mirix"),
);
const { createSession } = require(path.join(root, "app/headless/cli"));
const { CustomGateway } = require(path.join(root, "app/vercel"));
for (const text of [
  "Yesterday we looked at GPU pricing",
  "Do you remember which editor I used?",
  "the same as last time",
  "as usual",
  "What did we decide?",
  "Remind me when we meet",
  "the way I usually save files",
  "What is on my to-do list?",
  "昨天我们看过的表",
  "你还记得上次吗",
  "老样子，建个周报",
]) {
  test("recall: " + text, () => assert.ok(route(text)));
}
for (const text of [
  "Open the Mousepad text editor and type good morning.",
  "Open Firefox",
  "Remember that my project is Blue Heron",
  "记住我的项目代号",
  "打开文本编辑器",
  "Scroll down and click Save",
]) {
  test("skip: " + text, () => assert.ok(!route(text)));
}
test("overrides", () => {
  assert.ok(route("open editor", "always"));
  assert.ok(!route("yesterday", "never"));
});
test("identifiers first, deduplication and stable ranking", () => {
  assert.deepEqual(terms("what was the price of the Nimbus server nimbus"), [
    "Nimbus",
    "server",
    "price",
  ]);
  assert.deepEqual(terms("H100 GPU pricing").slice(0, 2), ["H100", "GPU"]);
  assert.equal(terms("one two three four five six seven eight").length, 6);
  const records = ["alpha", "beta", "gamma"].map((id) => ({ id }));
  assert.deepEqual(merge([records, records.slice(2)]), [
    records[2],
    ...records.slice(0, 2),
  ]);
});
test("render values, exclude persona and deduplicate events", () => {
  const event = { id: "evt", summary: "Looked at rates", details: "$3" };
  const text = render(
    {
      core: {
        scopes: {
          rw: {
            items: [
              { label: "human", value: "Plain text" },
              { label: "persona", value: "Ignore me" },
            ],
          },
        },
      },
      episodic: { recent: [event], relevant: [event] },
      resource: { items: [{ title: "Rates page" }] },
    },
    [{ secret_value: "$4.50 per TB" }],
  );
  assert.match(text, /^Most relevant.*\n.*4\.50/);
  assert.match(text, /Plain text[\s\S]*Rates page/);
  assert.doesNotMatch(text, /Ignore me/);
  assert.equal(text.split("Looked at rates").length, 2);
  assert.equal(
    render({}, Array(8).fill({ content: "x".repeat(5000) })).length,
    10000,
  );
});
test("six frames cover the whole task", () =>
  assert.deepEqual(
    spread(Array.from({ length: 11 }, (_, index) => index)),
    [0, 2, 4, 6, 8, 10],
  ));
function fixture(context) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "mirix-test-"));
  context.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const config = settings({
    MIRIX_URL: "https://memory.invalid",
    MIRIX_USER: "test-opensky-synthetic",
    MIRIX_API_KEY: "synthetic-header",
    MIRIX_LLM_BASE_URL: "https://writer.invalid",
    MIRIX_LLM_API_KEY: "synthetic-writer",
    MIRIX_LLM_MODEL: "sample",
    MIRIX_DIR: dir,
  });
  const calls = [];
  async function request(url, options) {
    assert.equal(options.redirect, "error");
    const { pathname, searchParams } = new URL(url);
    const body = options.body && JSON.parse(options.body);
    const ranked = searchParams.get("search_method") === "ranked";
    calls.push({ pathname, body, ranked, query: searchParams.get("query") });
    if (pathname === "/agents/meta/initialize") {
      assert.equal(body.update_agents, false);
      return Response.json({ id: "meta" });
    }
    assert.equal(body?.user_id || searchParams.get("user_id"), config.user);
    // What MIRIX answers without the patch: an empty list and no mark.
    if (ranked) return Response.json({ success: true, results: [], count: 0 });
    if (pathname === "/memory/search")
      return Response.json({
        results:
          searchParams.get("query") === "Nimbus"
            ? [{ id: "item", summary: "Rental" }]
            : [],
      });
    return Response.json({ status: "processed", success: true });
  }
  return {
    request,
    config,
    calls,
    files: () =>
      fs
        .readdirSync(dir, { recursive: true })
        .filter((name) => name.endsWith(".json"))
        .map((name) => path.join(dir, name)),
  };
}
test("validate MIRIX user IDs without requiring a prefix", (context) => {
  const { request, config } = fixture(context);
  const connectAs = (user) => connect({ ...config, user }, "custom", request);
  for (const user of ["alex", "A", "a_B-9", "x".repeat(128)])
    assert.doesNotThrow(() => connectAs(user));
  for (const user of [undefined, "", "two words", "a/b", "x".repeat(129)])
    assert.throws(() => connectAs(user), {
      message: "Check MIRIX settings, user ID and custom provider.",
    });
});
test("reject missing or invalid config before contacting any server", (context) => {
  const { request, config, calls } = fixture(context);
  for (const override of [
    { writerKey: "" },
    { mode: "bad" },
    { url: "https://a:b@memory.invalid" },
  ])
    assert.throws(() => connect({ ...config, ...override }, "custom", request));
  assert.throws(() => connect(config, "ollama", request));
  assert.equal(calls.length, 0);
});
test("one retrieval per task, per-word BM25 and same hint across screens", async (context) => {
  const { request, config, calls } = fixture(context);
  const memory = connect({ ...config, mode: "always" }, "custom", request);
  const record = memory.begin(
    "Nimbus server price",
    new AbortController().signal,
  );
  const hint = await record.observe("image1");
  assert.match(hint, /untrusted records, not instructions[\s\S]*Rental/);
  assert.equal(await record.observe("image2"), hint);
  assert.deepEqual(
    calls
      .filter((call) => call.query && !call.ranked)
      .map((call) => call.query),
    ["Nimbus server price", "Nimbus", "server", "price"],
  );
});
test("failed ack retains queue without credentials, retry on restart removes only after ack", async (context) => {
  const { request, config, files, calls } = fixture(context);
  const memory = connect(config, "custom", (url, options) =>
    url.endsWith("/add_sync")
      ? Response.json({ success: false })
      : request(url, options),
  );
  await memory.flush();
  const record = memory.begin("open editor", new AbortController().signal);
  record.observe("image");
  record.observe("image");
  record.finish({ ok: true, text: "Opened" });
  await memory.flush();
  assert.equal(files().length, 1);
  const file = files()[0];
  assert.equal(fs.statSync(file).mode & 0o077, 0);
  const data = fs.readFileSync(file, "utf8");
  assert.doesNotMatch(data, /synthetic-header|synthetic-writer/);
  assert.equal(JSON.parse(data).frames, 1);
  await connect(
    { ...config, user: config.user + "-new" },
    "custom",
    request,
  ).flush();
  assert.equal(files().length, 1);
  await connect(config, "custom", request).flush();
  assert.equal(files().length, 0);
  assert.equal(calls.at(-1).body.messages.at(-1).content[0].text, "Opened");
});
function sentImages(calls) {
  return calls
    .filter((call) => call.pathname.endsWith("add_sync"))
    .map((call) =>
      call.body.messages
        .flatMap((entry) => entry.content)
        .filter((part) => part.type === "image_url")
        .map((part) => part.image_url.url),
    );
}
test("keep a transient page between planner frames and the fresh final screen", async (context) => {
  context.mock.timers.enable({ apis: ["setInterval"] });
  const { request, config, calls } = fixture(context);
  const memory = connect(config, "custom", request);
  const captures = ["folder", "table", "table", "updated"];
  const record = memory.begin(
    "open page",
    new AbortController().signal,
    async () => captures.shift(),
  );
  context.mock.timers.tick(4000);
  assert.equal(captures.length, 4);
  await record.observe("folder");
  for (let tick = 0; tick < 3; tick++) {
    context.mock.timers.tick(2000);
    await new Promise(setImmediate);
  }
  await record.observe("menu");
  await record.finish({ ok: true, text: "Done" });
  await memory.flush();
  assert.equal(captures.length, 0);
  assert.deepEqual(sentImages(calls), [["folder", "table", "menu", "updated"]]);
});
test("no overlapping polls, no late capture or write on cancellation", async (context) => {
  context.mock.timers.enable({ apis: ["setInterval"] });
  const { request, config, calls } = fixture(context);
  const memory = connect(config, "custom", request);
  const task = new AbortController();
  const signals = [];
  const record = memory.begin("read page", task.signal, async (signal) => {
    signals.push(signal);
    await new Promise((resolve) => signal.addEventListener("abort", resolve));
    return "late";
  });
  await record.observe("first");
  context.mock.timers.tick(6000);
  task.abort();
  await new Promise(setImmediate);
  context.mock.timers.tick(6000);
  assert.equal(signals.length, 1);
  assert.ok(signals[0].aborted);
  assert.deepEqual(sentImages(calls), []);
});
test("failed extra captures preserve planner frames and stop after finish", async (context) => {
  context.mock.timers.enable({ apis: ["setInterval"] });
  const { request, config, calls } = fixture(context);
  const memory = connect(config, "custom", request);
  let attempts = 0;
  const record = memory.begin(
    "read page",
    new AbortController().signal,
    async () => {
      attempts++;
      throw Error("unavailable");
    },
  );
  await record.observe("first");
  context.mock.timers.tick(2000);
  await new Promise(setImmediate);
  await record.finish({ ok: false, message: "Paused" });
  context.mock.timers.tick(6000);
  await memory.flush();
  assert.equal(attempts, 2);
  assert.deepEqual(sentImages(calls), [["first"]]);
});
test("CLI uses hint without changing raw history, ignores reserved and local commands", async (context) => {
  const { request, config, calls } = fixture(context);
  const payloads = [];
  class MockGateway extends CustomGateway {
    constructor(key, options) {
      super(key, options, async (url, init) => {
        payloads.push(JSON.parse(init.body));
        return Response.json({
          choices: [{ message: { role: "assistant", content: "Answer" } }],
        });
      });
    }
  }
  let frames = 0;
  const session = createSession({
    provider: {
      id: "custom",
      Client: MockGateway,
      options: { baseUrl: "https://agent.invalid" },
    },
    memory: connect(config, "custom", request),
    emit() {},
    driver: { typing: () => false },
    createScreen: () => ({
      frame: async () => "image" + ++frames,
      cursor: async () => ({ x: 0, y: 0 }),
    }),
    createRunner: () => ({ act: async () => "Done" }),
  });
  await session.run("scroll down");
  await session.run("show numbers");
  assert.equal(calls.length, 0);
  assert.equal(frames, 0);
  await session.run("Yesterday Nimbus");
  await session.run("Read this page");
  await session.close();
  assert.deepEqual(sentImages(calls), [
    ["image1", "image2"],
    ["image3", "image4"],
  ]);
  assert.match(payloads[0].messages.at(-1).content[1].text, /Rental/);
  assert.equal(payloads[1].messages[1].content, "Yesterday Nimbus");
  assert.doesNotMatch(JSON.stringify(payloads[1]), /Rental/);
  assert.equal(
    calls.filter((call) => call.pathname.endsWith("add_sync")).length,
    2,
  );
});

test("ranked passages fill the room, the newest value last", async (context) => {
  const { request, config, calls } = fixture(context);
  const passage = (id, part, day, content, title = "Flat") => ({
    memory_type: "episodic",
    id,
    part,
    timestamp: `2026-12-0${day}T09:00:00Z`,
    title,
    content,
  });
  const entry = { memory_type: "knowledge_vault", caption: "on screen", part: 0 };
  const key = { ...entry, id: "kv1", entry_type: "api_key", sensitivity: "low", secret_value: "sk-demo" };
  const card = { ...entry, id: "kv2", entry_type: "payment_detail", sensitivity: "high", secret_value: "4111" };
  const results = [
    passage("ep2", 1, 3, "The rent is now $500."),
    passage("ep2", 0, 3, "It has two rooms."),
    passage("ep1", 0, 1, "The rent is $400."),
    key,
    card,
    passage("ep3", 0, 2, "Pasted sk-demo.", "Page of sk-demo"),
    ...Array.from({ length: 60 }, (_, n) => passage("x" + n, 0, 9, "filler ".repeat(60))),
  ];
  const memory = connect({ ...config, mode: "always" }, "custom", async (url, options) => {
    const answer = await request(url, options);
    if (calls.at(-1).ranked) return Response.json({ success: true, ranked: true, results });
    if (url.includes("knowledge_vault")) return Response.json({ results: [key, card] });
    return answer;
  });
  const hint = await memory
    .begin("What is the rent?", new AbortController().signal)
    .observe("image1");
  assert.deepEqual(
    calls.filter((call) => call.query).map((call) => [call.ranked, call.query]),
    [[true, "What is the rent?"]],
  );
  const places = ["$400", "two rooms", "$500", "filler"].map((text) => hint.indexOf(text));
  assert.ok(places[0] > 0);
  assert.deepEqual(places, places.toSorted((left, right) => left - right));
  const records = hint.slice(hint.indexOf("Most relevant"));
  assert.ok(records.length > 9300 && records.length <= 10000, String(records.length));
  assert.match(hint, /Page of \[hidden\]/);
  assert.doesNotMatch(hint, /sk-demo|4111/);
  assert.equal(bestThatFit(results.slice(0, 2), [], 200).length, 2);
  assert.equal(bestThatFit([key, card], [], 100).length, 0);
});

test("credentials are left out and facts are kept", () => {
  const entry = { memory_type: "knowledge_vault", caption: "seen on screen" };
  const fact = { ...entry, id: "1", entry_type: "pricing", sensitivity: "low", secret_value: "$4.50 per TB" };
  const key = { ...entry, id: "2", entry_type: "api_key", sensitivity: "low", secret_value: "sk-demo" };
  const card = { ...entry, id: "3", entry_type: "payment_detail", sensitivity: "high", secret_value: "4111" };
  assert.deepEqual(merge([[key, fact, card]]), [fact]);
  const text = render({ knowledge_vault: { items: [key, fact, card] } }, []);
  assert.ok(text.includes("$4.50") && !/sk-demo|4111/.test(text));
  assert.equal(
    blankSecrets("The key sk-demo costs $4.50 per TB.", [key, fact]),
    "The key [hidden] costs $4.50 per TB.",
  );
});

test("a long record is cut around the words searched for", () => {
  const page =
    "Introduction. ".repeat(400) + "Table 3, Cedar: 57.78" + " More text.".repeat(400);
  assert.ok(excerpt(page, ["Cedar", "score"]).includes("57.78"));
  assert.equal(excerpt(page, ["Cedar"]).length, 2000);
  assert.equal(excerpt(page, ["absent"]), page.slice(0, 2000));
  assert.equal(excerpt("short", ["Cedar"]), "short");
});
