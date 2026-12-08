const path = require("node:path");
module.exports = {
  testDir: __dirname,
  testMatch: "student.spec.cjs",
  timeout: 20000,
  workers: 1,
  outputDir: path.resolve(__dirname, "../../build/product/test-results"),
  snapshotPathTemplate: "{testDir}/goldens/{projectName}/{arg}{ext}",
  projects: [[1440, 900], [390, 844]].map(([width, height]) => ({
    name: String(width),
    use: { viewport: { width, height }, channel: process.env.CHROME_CHANNEL || "chrome",
      offline: true, contextOptions: { reducedMotion: "reduce" }, trace: "on" },
  })),
};
