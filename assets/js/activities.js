/* Renders the /activities/ timeline from window.__ACTIVITIES__ (populated
 * inline by _pages/activities.md from _data/activities.yml). Maps are built
 * with Leaflet, loaded by the theme itself when a page sets `map: true`. */

(function () {
  const ICONS = {
    Hike: 'fa-person-hiking',
    Walk: 'fa-person-walking',
    Snowshoe: 'fa-person-hiking',
    Run: 'fa-person-running',
    TrailRun: 'fa-person-running',
    Ride: 'fa-person-biking',
    GravelRide: 'fa-person-biking',
    MountainBikeRide: 'fa-person-biking',
    EBikeRide: 'fa-person-biking',
    VirtualRide: 'fa-person-biking',
    AlpineSki: 'fa-person-skiing',
    BackcountrySki: 'fa-person-skiing',
    NordicSki: 'fa-person-skiing-nordic',
    Snowboard: 'fa-person-snowboarding',
    RockClimbing: 'fa-mountain',
  };
  const DEFAULT_ICON = 'fa-location-dot';

  function decodePolyline(str, precision) {
    precision = Math.pow(10, precision || 5);
    let index = 0;
    let lat = 0;
    let lng = 0;
    const coords = [];

    while (index < str.length) {
      let shift = 0;
      let result = 0;
      let byte;
      do {
        byte = str.charCodeAt(index++) - 63;
        result |= (byte & 0x1f) << shift;
        shift += 5;
      } while (byte >= 0x20);
      lat += result & 1 ? ~(result >> 1) : result >> 1;

      shift = 0;
      result = 0;
      do {
        byte = str.charCodeAt(index++) - 63;
        result |= (byte & 0x1f) << shift;
        shift += 5;
      } while (byte >= 0x20);
      lng += result & 1 ? ~(result >> 1) : result >> 1;

      coords.push([lat / precision, lng / precision]);
    }
    return coords;
  }

  function formatDate(iso) {
    const d = new Date(iso);
    return d.toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' });
  }

  function formatDuration(seconds) {
    const h = Math.floor(seconds / 3600);
    const m = Math.round((seconds % 3600) / 60);
    return h > 0 ? `${h}h ${m}m` : `${m}m`;
  }

  function formatDistance(meters) {
    return (meters / 1000).toLocaleString('en-GB', { maximumFractionDigits: 1 }) + ' km';
  }

  function themeColor() {
    const v = getComputedStyle(document.documentElement).getPropertyValue('--global-theme-color');
    return v && v.trim() ? v.trim() : '#dc3645';
  }

  function activityCard(activity) {
    const icon = ICONS[activity.sport_type] || ICONS[activity.type] || DEFAULT_ICON;
    const card = document.createElement('div');
    card.className = 'activity-card';
    card.innerHTML = `
      <div class="activity-map" data-polyline="${activity.polyline}"></div>
      <div class="activity-info">
        <div class="activity-name">
          <a href="https://www.strava.com/activities/${activity.id}" target="_blank" rel="noopener">${activity.name}</a>
        </div>
        <div class="activity-meta">
          <span><i class="fa-solid ${icon}"></i>${formatDate(activity.start_date)}</span>
          <span><i class="fa-solid fa-ruler"></i>${formatDistance(activity.distance_m)}</span>
          <span><i class="fa-solid fa-mountain"></i>${Math.round(activity.elevation_gain_m)} m</span>
          <span><i class="fa-solid fa-stopwatch"></i>${formatDuration(activity.moving_time_s)}</span>
        </div>
      </div>
    `;
    return card;
  }

  function yearSection(year, activities) {
    const totalKm = activities.reduce((s, a) => s + a.distance_m, 0) / 1000;
    const totalElevation = activities.reduce((s, a) => s + a.elevation_gain_m, 0);

    const details = document.createElement('details');
    details.className = 'activities-year';
    details.open = year === new Date().getFullYear().toString();

    const summary = document.createElement('summary');
    summary.innerHTML = `
      <span class="activities-year-label">${year}</span>
      <span class="activities-year-stats">${activities.length} activities &middot; ${totalKm.toLocaleString(
        'en-GB',
        { maximumFractionDigits: 0 }
      )} km &middot; ${Math.round(totalElevation).toLocaleString('en-GB')} m elevation</span>
    `;
    details.appendChild(summary);

    activities.forEach((a) => details.appendChild(activityCard(a)));
    details.addEventListener('toggle', initVisibleMaps);
    return details;
  }

  function initVisibleMaps() {
    document.querySelectorAll('.activity-map:not([data-initialized])').forEach((el) => {
      if (el.getClientRects().length === 0) return; // inside a closed <details>
      observer.observe(el);
    });
  }

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        const el = entry.target;
        observer.unobserve(el);
        el.dataset.initialized = 'true';
        const latlngs = decodePolyline(el.dataset.polyline);
        if (!latlngs.length) return;
        const map = L.map(el, {
          zoomControl: false,
          dragging: false,
          scrollWheelZoom: false,
          doubleClickZoom: false,
          touchZoom: false,
          attributionControl: false,
        });
        L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19 }).addTo(map);
        const line = L.polyline(latlngs, { color: themeColor(), weight: 3 }).addTo(map);
        map.fitBounds(line.getBounds(), { padding: [6, 6] });
      });
    },
    { rootMargin: '200px' }
  );

  function render() {
    const container = document.getElementById('activities-timeline');
    const activities = window.__ACTIVITIES__ || [];
    if (!container || !activities.length) return;

    const byYear = {};
    activities.forEach((a) => {
      const year = a.start_date.slice(0, 4);
      (byYear[year] = byYear[year] || []).push(a);
    });

    container.innerHTML = '';
    Object.keys(byYear)
      .sort((a, b) => b - a)
      .forEach((year) => container.appendChild(yearSection(year, byYear[year])));

    initVisibleMaps();
  }

  document.addEventListener('DOMContentLoaded', render);
})();
