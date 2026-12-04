---
layout: page
permalink: /repositories/
title: repositories
description: a few of my public repositories.
nav: true
nav_order: 3
---

<div class="repositories d-flex flex-wrap flex-md-row flex-column justify-content-between align-items-center">
  {% if site.data.repositories.github_users %}
    <div class="repositories d-flex flex-wrap flex-md-row flex-column">
      {% for user in site.data.repositories.github_users %}
        {% include repository/repo_user.liquid username=user %}
      {% endfor %}
    </div>
  {% endif %}

  {% if site.data.repositories.github_repos %}
    <div class="repositories d-flex flex-wrap flex-md-row flex-column">
      {% for repo in site.data.repositories.github_repos %}
        {% include repository/repo.liquid repository=repo %}
      {% endfor %}
    </div>
  {% endif %}
</div>

{% if site.repo_trophies.enabled %}
<div class="repositories d-flex flex-wrap flex-md-row flex-column justify-content-between align-items-center">
  {% include repository/repo_trophies.liquid username=site.data.repositories.github_users[0] %}
</div>
{% endif %}
