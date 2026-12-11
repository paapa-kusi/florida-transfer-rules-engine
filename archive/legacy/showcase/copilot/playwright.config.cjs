const path = require("node:path");
module.exports = {
  testDir: __dirname,
  testMatch: "student.spec.cjs",
  timeout: 60000,
  expect: { timeout: 15000 },
  workers: 1,
  outputDir: path.resolve(__dirname, "../../build/product/iteration-2/test-results"),
  snapshotPathTemplate: "{testDir}/goldens/{projectName}/{arg}{ext}",
  projects: [[1440, 900], [390, 844]].map(([width, height]) => ({
    name: String(width),
    use: { viewport: { width, height }, channel: process.env.CHROME_CHANNEL || "chrome",
      offline: true, contextOptions: { reducedMotion: "reduce" }, trace: "on" },
  })),
};
