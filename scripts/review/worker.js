// Each job runs on a separate thread. A slow pattern cannot block typing.
self.onmessage = ({data}) => {
  const {text, domain, rules} = data;
  self.postMessage(score(text, domain, {[domain]: rules}));
};
