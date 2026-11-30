// Cucumber-js configuration: `npx cucumber-js` in this folder runs the "default" profile.
module.exports = {
  default: {
    paths: ["features/**/*.feature"],
    require: ["features/**/*.js"],
    format: ["progress"],
  },
};
