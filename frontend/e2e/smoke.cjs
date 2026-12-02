// Teste ponta a ponta (Playwright como biblioteca). Uso: node e2e/smoke.cjs  (servidor em BASE_URL, padrão http://localhost:8000)
const { chromium } = require("playwright");
const { execFileSync } = require("child_process");
const path = require("path");
const fs = require("fs");
const os = require("os");
const assert = require("assert");

const BASE = process.env.BASE_URL || "http://localhost:8000";
const FONTES = path.resolve(__dirname, "../../backend/tests/fixtures/fontes");
const TEXTO = "Texto editado & <teste>";

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => { throw e; });
  await page.goto(BASE);

  await page.setInputFiles("[data-testid=input-arquivos]", fs.readdirSync(FONTES).map((f) => path.join(FONTES, f)));
  await page.getByText(/DFC refere-se a 31\/10\/2026/).waitFor();

  await page.getByRole("tab", { name: "Design" }).click();
  await page.getByRole("radio", { name: /Verde e Branco/ }).check();

  await page.getByRole("tab", { name: /Prévia e edição/ }).click();
  const alvo = page.locator('[data-testid^="par-BF-"]').first();
  await alvo.fill(TEXTO);
  await alvo.press("Tab");
  await page.getByRole("button", { name: "Salvar alterações" }).click();
  await page.waitForFunction(() => [...document.querySelectorAll("button")].find((b) => b.textContent === "Salvar alterações")?.disabled);

  await page.reload();
  await page.getByRole("tab", { name: /Prévia e edição/ }).click();
  assert.strictEqual((await page.locator('[data-testid^="par-BF-"]').first().textContent()), TEXTO, "edição não sobreviveu ao recarregar");

  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("button", { name: "Baixar Word" }).click()]);
  const destino = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "e2e-")), download.suggestedFilename());
  await download.saveAs(destino);
  await browser.close();

  const py = `
import sys, zipfile, re
x = zipfile.ZipFile(sys.argv[1]).read("word/document.xml").decode("utf8")
corpo = x.split("NOTAS EXPLICATIVAS")[-1]
print(int("Texto editado &amp; &lt;teste&gt;" in x), len(re.findall(r'w:pStyle w:val="Ttulo1"', corpo)), int("1E6B52" in x))
`;
  const [achou, h1, verde] = execFileSync("python3", ["-I", "-c", py, destino]).toString().trim().split(" ").map(Number);
  assert.strictEqual(achou, 1, "texto editado ausente no docx");
  assert.ok(h1 >= 21, `esperava ≥ 21 títulos de nível 1 após NOTAS EXPLICATIVAS, achei ${h1}`);
  assert.strictEqual(verde, 1, "paleta verde ausente no docx");
  console.log("e2e ok:", path.basename(destino), { h1 });
})().catch((e) => { console.error(e); process.exit(1); });
