const express = require('express');
const app = express();
const port = 3000;

app.get('/', (req, res) => {
  res.send('Hello from kginiatullina20-bot! Version 1.0');
});

app.listen(port, () => {
  console.log(App listening at http://localhost:);
});
