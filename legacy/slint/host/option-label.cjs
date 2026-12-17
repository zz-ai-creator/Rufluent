// Convert option child text once when building the model. Leave values and explicit labels alone.
function optionLabel(text) {
    return text.replace(/[\t\n\f\r ]+/g, ' ').replace(/^ | $/g, '');
}
module.exports = { optionLabel };
