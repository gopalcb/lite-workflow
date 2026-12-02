// Invoked by Playwright MCP with validated JSON input. Only this file supplies code.
async function runBrowserStep(defaultPage, step) {
  const context = defaultPage.context();
  const stateKey = Symbol.for("local-playwright-ui-state");
  const watchKey = "__localPlaywrightUiWatch";
  const eventLimit = 75;
  const timeout = step.timeout;

  function clean(value, limit = 500) {
    return String(value ?? "")
      .replace(/(https?:\/\/[^\s"'<>?#]+)(?:[?#][^\s"'<>]*)/gi, "$1")
      .replace(/\b(Bearer)\s+[\w.+=/-]+/gi, "$1 [redacted]")
      .replace(/\b(authorization|cookie|password|token|api[-_ ]?key)(["']?\s*[:=]\s*)[^\s,;}]+/gi,
        "$1$2[redacted]")
      .slice(0, limit);
  }

  function urlWithoutData(value) {
    try {
      const url = new URL(value);
      if (url.protocol !== "http:" && url.protocol !== "https:") return url.protocol;
      return clean(url.origin + url.pathname);
    } catch {
      return "";
    }
  }

  function watchDocument(key) {
    if (window[key]?.document === document) return;
    const watch = { document, mutations: [], animation: [], mutationsTotal: 0, animationTotal: 0 };
    Object.defineProperty(window, key, { value: watch, configurable: true });
    const label = node => {
      const element = node.nodeType === Node.ELEMENT_NODE ? node : node.parentElement;
      return element ? element.localName + (element.id ? "#" + element.id.slice(0, 75) : "") : "";
    };
    const keep = (name, event) => {
      watch[name + "Total"]++;
      if (watch[name].length >= 100) watch[name].shift();
      watch[name].push(event);
    };
    new MutationObserver(records => {
      const time = Math.round(performance.now());
      for (const record of records) {
        keep("mutations", {
          time, type: record.type, target: label(record.target), attribute: record.attributeName,
          added: [...record.addedNodes].slice(0, 4).map(label),
          removed: [...record.removedNodes].slice(0, 4).map(label),
        });
      }
    }).observe(document, {
      subtree: true, attributes: true, childList: true, characterData: true,
    });
    for (const type of [
      "animationstart", "animationend", "animationiteration", "animationcancel",
      "transitionrun", "transitionstart", "transitionend", "transitioncancel",
    ]) {
      document.addEventListener(type, event => {
        keep("animation", {
          type, time: Math.round(performance.now()), target: label(event.target),
          name: event.animationName ?? event.propertyName, elapsed_seconds: event.elapsedTime,
        });
      }, true);
    }
  }

  function record(state, kind, event) {
    const events = state.events[kind];
    state.totals[kind]++;
    if (events.length === eventLimit) events.shift();
    events.push({ time: Date.now(), ...event });
  }

  if (step.action === "setup") {
    const origins = new Set(step.origins);
    const state = {
      origins, activePage: defaultPage,
      requests: new WeakMap(),
      requestCount: 0,
      events: { console: [], requests: [], page_errors: [], dialogs: [] },
      totals: { console: 0, requests: 0, page_errors: 0, dialogs: 0 },
    };
    context[stateKey] = state;
    context.setDefaultTimeout(timeout);
    context.setDefaultNavigationTimeout(timeout);
    await context.addInitScript(watchDocument, watchKey);
    await context.route("**/*", async route => {
      const url = new URL(route.request().url());
      if (origins.has(url.origin)) await route.continue();
      else await route.abort("blockedbyclient");
    });
    await context.routeWebSocket("**/*", socket => {
      const origin = new URL(socket.url());
      origin.protocol = origin.protocol === "wss:" ? "https:" : "http:";
      if (origins.has(origin.origin)) socket.connectToServer();
      else socket.close({ code: 1008, reason: "Origin is outside the run" }).catch(() => {});
    });
    function handleDialog(dialog) {
      record(state, "dialogs", {
        type: dialog.type(), message: clean(dialog.message()),
      });
    }
    defaultPage.on("dialog", handleDialog);
    context.on("page", page => page.on("dialog", handleDialog));
    context.on("console", message => {
      record(state, "console", {
        level: message.type(), text: clean(message.text()),
        source: urlWithoutData(message.location().url), line: message.location().lineNumber + 1,
      });
    });
    context.on("weberror", error => {
      record(state, "page_errors", {
        text: clean(error.error().message), stack: clean(error.error().stack, 1300),
        url: urlWithoutData(error.page()?.url()),
      });
    });
    function requestInfo(request) {
      const record = state.requests.get(request);
      return {
        request_id: record?.id, elapsed_ms: record ? Date.now() - record.time : undefined,
        method: request.method(), url: urlWithoutData(request.url()), resource: request.resourceType(),
      };
    }
    context.on("request", request => {
      state.requests.set(request, { id: ++state.requestCount, time: Date.now() });
      record(state, "requests", { phase: "request", ...requestInfo(request) });
    });
    context.on("response", response => {
      record(state, "requests", {
        phase: "response", ...requestInfo(response.request()), status: response.status(),
      });
    });
    context.on("requestfailed", request => {
      record(state, "requests", {
        phase: "failed", ...requestInfo(request), error: clean(request.failure()?.errorText),
      });
    });
    await defaultPage.setViewportSize(step.viewport);
    return { ok: true, data: { viewport: step.viewport } };
  }

  const state = context[stateKey];
  if (!state) return { ok: false, error: "Browser session lost. Start another run." };
  const page = state.activePage.isClosed() ? defaultPage : state.activePage;
  state.activePage = page;

  function requireValue(value, description) {
    if (value == null) throw new Error("Provide " + description + ".");
    return value;
  }

  function locator(target) {
    requireValue(target, "a target");
    const root = target.frame ? page.frameLocator(target.frame) : page;
    let match;
    if (target.css) match = root.locator(target.css);
    else if (target.test_id) match = root.getByTestId(target.test_id);
    else if (target.text) match = root.getByText(target.text, { exact: target.exact ?? true });
    else match = root.getByRole(target.role, { name: target.name, exact: target.exact ?? true });
    return target.nth == null ? match : match.nth(target.nth);
  }

  function allowed(url) {
    const parsed = new URL(url);
    return state.origins.has(parsed.origin) && !parsed.username && !parsed.password;
  }

  async function documentEvents(kind, target) {
    const source = target?.frame ? page.frameLocator(target.frame).locator("html") : page.locator("html");
    return source.evaluate((_, input) => {
      const watch = window[input.key];
      if (!watch) return { total: 0, events: [] };
      return {
        total: watch[input.kind + "Total"],
        events: watch[input.kind].slice(-60),
      };
    }, { key: watchKey, kind }, { timeout });
  }

  async function inspect(target, properties) {
    return locator(target).evaluate((element, keys) => {
      const bounds = element.getBoundingClientRect();
      const computed = getComputedStyle(element);
      return {
        tag: element.localName, id: element.id, role: element.getAttribute("role"),
        text: (element.innerText ?? element.textContent ?? "").trim().slice(0, 700),
        styles: Object.fromEntries(keys.map(key => [key, computed.getPropertyValue(key)])),
        box: { x: bounds.x, y: bounds.y, width: bounds.width, height: bounds.height },
        viewport: { width: innerWidth, height: innerHeight },
        scroll: { width: document.documentElement.scrollWidth, height: document.documentElement.scrollHeight },
        reduced_motion: matchMedia("(prefers-reduced-motion: reduce)").matches,
      };
    }, properties, { timeout });
  }

  async function animation(target) {
    const element = target ? locator(target) : page.locator("html");
    const active = await element.evaluate(node => node.getAnimations({ subtree: true })
      .slice(0, 25).map(item => {
        const timing = item.effect?.getComputedTiming();
        return {
          name: item.animationName ?? item.transitionProperty ?? item.id,
          state: item.playState, time_ms: item.currentTime, duration_ms: timing?.duration,
          progress: timing?.progress, iterations: String(timing?.iterations),
        };
      }), undefined, { timeout });
    return { active, ...await documentEvents("animation", target) };
  }

  function diagnostics() {
    const { console: messages, requests, page_errors, dialogs } = state.events;
    return {
      totals: state.totals, console: messages, requests, page_errors, dialogs,
      dropped: Object.fromEntries(Object.entries(state.totals)
        .map(([kind, count]) => [kind, count - state.events[kind].length])),
    };
  }

  async function assertion() {
    const kind = requireValue(step.kind, "an assertion kind");
    const wait = step.ms ?? timeout;
    const until = Date.now() + wait;
    const name = step.name;
    const value = step.value;
    if (["text", "contains_text", "value", "attribute", "css", "count", "url", "console",
      "request", "request_failed", "page_error", "animation_event", "mutation"].includes(kind)) {
      requireValue(value, "an expected value");
    }
    if (kind === "attribute" || kind === "css") requireValue(name, "a property name");

    async function read() {
      const includes = actual => typeof actual === "string" && actual.includes(value);
      if (kind === "url") {
        const actual = page.url();
        return [actual === value || (value.startsWith("/") && new URL(actual).pathname === value),
          urlWithoutData(actual)];
      }
      if (kind === "console" || kind === "page_error") {
        return matched(kind === "console" ? state.events.console : state.events.page_errors,
          entry => (!name || entry.level === name) && includes(entry.text));
      }
      if (kind === "request" || kind === "request_failed") {
        return matched(state.events.requests, entry =>
          entry.phase === (kind === "request" ? "response" : "failed")
          && (!name || name.toUpperCase() === entry.method)
          && (step.status == null || step.status === entry.status)
          && includes(entry.url));
      }
      if (kind === "animation_event" || kind === "mutation") {
        const events = await documentEvents(kind === "mutation" ? "mutations" : "animation", step.target);
        return matched(events.events, entry => (!name || entry.type === name)
          && (includes(entry.target) || includes(entry.name) || includes(entry.attribute)));
      }
      const target = locator(step.target);
      if (kind === "count") {
        const count = await target.count();
        return [String(count) === value, count];
      }
      if (kind === "visible" || kind === "hidden") {
        const visible = await target.isVisible();
        return [visible === (kind === "visible"), visible ? "visible" : "hidden"];
      }
      const count = await target.count();
      if (count !== 1) return [false, { matches: count }];
      const options = { timeout: Math.max(1, Math.min(timeout, until - Date.now())) };
      if (kind === "enabled" || kind === "disabled") {
        const enabled = await target.isEnabled(options);
        return [enabled === (kind === "enabled"), enabled ? "enabled" : "disabled"];
      }
      if (kind === "checked") {
        const actual = await target.isChecked(options);
        return [actual === (value !== "false"), actual];
      }
      if (kind === "focused") {
        const actual = await target.evaluate(node => node.matches(":focus"), undefined, options);
        return [actual, actual];
      }
      if (kind === "value") {
        const actual = await target.inputValue(options);
        return [actual === value, actual === value ? "matches" : "different value"];
      }
      let actual;
      if (kind === "attribute") actual = await target.getAttribute(name, options);
      else if (kind === "css") {
        actual = await target.evaluate((node, key) => getComputedStyle(node).getPropertyValue(key),
          name, options);
      } else actual = (await target.textContent(options))?.replace(/\s+/g, " ").trim();
      return [kind === "contains_text" ? includes(actual) : actual === value, clean(actual)];
    }

    function matched(entries, predicate) {
      const found = entries.findLast(predicate);
      return [Boolean(found), found ?? { matching_events: 0, recent_events: entries.length }];
    }

    let pass, actual;
    do {
      try {
        [pass, actual] = await read();
      } catch (error) {
        if (error.name !== "TimeoutError") throw error;
        [pass, actual] = [false, "Element or document changed before it could be read"];
      }
      if (pass || Date.now() >= until) break;
      await page.waitForTimeout(Math.min(80, Math.max(0, until - Date.now())));
    } while (true);
    const expected = kind === "value" ? "[provided value]" : clean(value ?? kind);
    return { pass, kind, actual, name, expected };
  }

  try {
    if (page.url() !== "about:blank" && !allowed(page.url())
      && !["diagnostics", "navigate", "tabs", "tab_select", "tab_close"].includes(step.action)) {
      throw new Error("Active page left the allowed origins.");
    }
    let data = null;
    switch (step.action) {
      case "navigate": {
        const url = new URL(requireValue(step.value, "a URL"), page.url()).href;
        if (!allowed(url)) throw new Error("Navigation target is outside the allowed origins.");
        const response = await page.goto(url, { waitUntil: "domcontentloaded" });
        data = { status: response?.status(), url: urlWithoutData(page.url()) };
        break;
      }
      case "back": await page.goBack({ waitUntil: "domcontentloaded" }); break;
      case "forward": await page.goForward({ waitUntil: "domcontentloaded" }); break;
      case "reload": await page.reload({ waitUntil: "domcontentloaded" }); break;
      case "tabs":
        data = context.pages().map((tab, index) => ({
          index, active: tab === page, url: urlWithoutData(tab.url()),
        }));
        break;
      case "tab_select": {
        const index = requireValue(step.index, "a tab index");
        const until = Date.now() + (step.ms ?? timeout);
        let tab = context.pages()[index];
        while (!tab && Date.now() < until) {
          await page.waitForTimeout(50);
          tab = context.pages()[index];
        }
        if (!tab || (tab.url() && tab.url() !== "about:blank" && !allowed(tab.url()))) {
          throw new Error("Tab is missing or outside the allowed origins.");
        }
        state.activePage = tab;
        await tab.bringToFront();
        break;
      }
      case "tab_close": {
        const tabs = context.pages();
        const tab = step.index == null ? page : tabs[step.index];
        if (tabs.length < 2 || !tab) throw new Error("No secondary tab to close.");
        await tab.close();
        if (tab === page) state.activePage = tabs.find(candidate => candidate !== tab);
        break;
      }
      case "click": {
        const target = locator(step.target);
        if (step.opens_tab) {
          const [popup] = await Promise.all([page.waitForEvent("popup", { timeout }), target.click()]);
          data = { tab_index: context.pages().indexOf(popup), url: urlWithoutData(popup.url()) };
        } else await target.click();
        break;
      }
      case "double_click": await locator(step.target).dblclick(); break;
      case "hover": await locator(step.target).hover(); break;
      case "fill": await locator(step.target).fill(requireValue(step.value, "a value")); break;
      case "type":
        await locator(step.target).pressSequentially(requireValue(step.value, "a value"));
        break;
      case "press": {
        const keyboard = step.target ? locator(step.target) : page.keyboard;
        await keyboard.press(requireValue(step.value, "a Playwright key"));
        break;
      }
      case "focus": await locator(step.target).focus(); break;
      case "blur": await locator(step.target).blur(); break;
      case "check": await locator(step.target).check(); break;
      case "uncheck": await locator(step.target).uncheck(); break;
      case "select":
        await locator(step.target).selectOption(step.name ? { label: step.name }
          : { value: requireValue(step.value, "an option value or label") });
        break;
      case "drag": await locator(step.target).dragTo(locator(step.destination)); break;
      case "scroll": await locator(step.target).scrollIntoViewIfNeeded(); break;
      case "wheel": await page.mouse.wheel(step.x ?? 0, step.y ?? 0); break;
      case "mouse_move":
        await page.mouse.move(requireValue(step.x, "x"), requireValue(step.y, "y"));
        break;
      case "viewport": await page.setViewportSize(requireValue(step.viewport, "a viewport")); break;
      case "motion":
        if (!["reduce", "no-preference"].includes(step.value)) {
          throw new Error("Use reduce or no-preference.");
        }
        await page.emulateMedia({ reducedMotion: step.value });
        break;
      case "snapshot": {
        const root = step.target ? locator(step.target) : page.locator("body");
        const snapshot = await root.ariaSnapshot({ timeout });
        data = { aria: clean(snapshot, 7500), truncated: snapshot.length > 7500 };
        break;
      }
      case "inspect":
        data = await inspect(step.target, step.properties?.length ? step.properties : [
          "display", "visibility", "opacity", "color", "background-color", "border-radius",
          "font-size", "line-height", "padding", "gap", "position", "transform",
          "animation-duration", "transition-duration",
        ]);
        data.text = clean(data.text);
        break;
      case "animation": data = await animation(step.target); break;
      case "mutations": data = await documentEvents("mutations", step.target); break;
      case "diagnostics": data = diagnostics(); break;
      case "screenshot": {
        const options = { path: step.artifact, timeout, animations: "allow" };
        if (step.target) await locator(step.target).screenshot(options);
        else await page.screenshot({ ...options, fullPage: step.full_page });
        data = { screenshot: step.artifact.split("/").at(-1) };
        break;
      }
      case "assert": data = await assertion(); break;
      case "wait": await page.waitForTimeout(requireValue(step.ms, "ms")); break;
      default: throw new Error("Unsupported browser action.");
    }
    if (!["diagnostics", "tabs", "tab_select", "tab_close"].includes(step.action)
        && page.url() !== "about:blank" && !allowed(page.url())) {
      return { ok: false, error: "Active page left the allowed origins." };
    }
    return { ok: true, data };
  } catch (error) {
    return { ok: false, error: clean(error.message, 750) };
  }
}
