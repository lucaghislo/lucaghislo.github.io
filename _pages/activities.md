---
layout: page
title: activities
permalink: /activities/
description: a timeline of hikes and rides, built from GPX tracks.
nav: true
nav_order: 3
map: true
---

<div id="activities-timeline" class="activities-timeline">
  <p class="activities-empty">No activities yet.</p>
</div>

<p class="activities-attribution">Maps &copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors.</p>

<script>
  window.__ACTIVITIES__ = {{ site.data.activities | jsonify }};
</script>
<script defer src="{{ '/assets/js/activities.js' | relative_url }}"></script>
