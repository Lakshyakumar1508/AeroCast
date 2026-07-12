async function fetchForecastByBrowser() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject("Geolocation not supported");
      return;
    }
    navigator.geolocation.getCurrentPosition(async (pos) => {
      const lat = pos.coords.latitude;
      const lon = pos.coords.longitude;
      try {
        const res = await fetch("/api/forecast/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ lat, lon })
        });
        if (!res.ok) {
          const txt = await res.text();
          reject(txt);
          return;
        }
        const data = await res.json();
        resolve(data);
      } catch (e) {
        reject(e);
      }
    }, (err) => {
      reject(err.message || "User denied geolocation");
    }, { enableHighAccuracy: false, timeout: 10000 });
  });
}
