# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.6.8] - 2026-12-28

### Changed

- ⚡️(ap) skip needless cache clears on course run sync
  Richie 3.5.1 reindexes the course, invalidates the cache of every CMS page
  and clears the search cache on every course run synchronization, even when
  the data is the stored one or only the enrollment count changed (the LMS
  synchronizes on every enrollment). A backport of openfun/richie#2883 now
  skips all of it when nothing changed, and the reindex and the search cache
  clear when only `enrollment_count` changed.
  The new setting
  `RICHIE_COURSE_RUN_SYNC_CLEAR_PAGE_CACHE_ON_ENROLLMENT_COUNT_CHANGE`
  (environment variable prefixed with `DJANGO_`, default `true`: the page
  cache is still invalidated) keeps the page cache in that case; the
  enrollment count shown on the course page then lags up to the page cache
  duration, and so do the states of the course glimpses (enrollment open,
  ongoing, archived) on programme and organization pages.
  Behaviour change: Richie sent `post_publish` on every synchronization, which
  also copied the draft course settings (`code`, `duration`, `effort`,
  `is_listed`, `is_self_paced`) and every draft course run to the public page.
  Identical and enrollment-only synchronizations no longer do, so unpublished
  changes of a course need "Publish", as its page says.
  Related to: fccn/nau-technical#1221
- ⚡️(ap) compute the best course run once per course instance
  `Course.best_course_run` ran a query on every access, and the course glimpse
  evaluated it about 20 times per course. Rendering a programme page with 24
  courses ran 2,168 queries, 696 of them on the course run table; now 1,424
  and 96. The result is kept on the course instance (one request), with a patch
  applied only on the Richie version it was written for (3.5.1).
  Related to: fccn/nau-technical#1221

## [1.6.7] - 2026-12-18

### Changed

- ⚡️(ap) cache the compiled templates in production
  The `loaders` option set in the base settings disables Django's default
  cached template loader, so every render read and compiled the templates
  again. A page that is not in the CMS page cache (a programme page with
  24 course glimpses takes 3 to 8 s) now spends less time rendering.
  Related to: fccn/nau-technical#1221

## [1.6.6] - 2026-12-15

### Fixed

- 🐛(ap) define the search cache
  Richie 3.2 clears the `search` cache when a course run is synchronized.
  Without it, `POST /api/v1.0/course-runs-sync/` failed with
  `InvalidCacheBackendError: The connection 'search' doesn't exist.`
  (HTTP 500, logged after an internal `KeyError: 'search'`) after the CMS
  page cache was already invalidated, and the remaining course runs of the
  request were not synchronized.
  Related to: fccn/nau-technical#1221

## [1.6.5] - 2026-12-13

### Fixed

- 🐛(ap) return to the AP site after login and register from the user menu
  Related to: fccn/nau-technical#1209

## [1.6.4] - 2026-12-09

### Fixed

- 🐛(ap) accept an empty session in the Open edX course key redirect
  Related to: fccn/nau-technical#1203

## [1.6.3] - 2026-12-07

### Fixed

- 📌(ap) pin djangocms-video version
  richie leaves djangocms-video as an unpinned transitive dependency, so a
  fresh image build resolved 3.2.0, which adds database migrations
  0012-0014 (`autoplay` and `show_controls` columns, `HlsStreamSource`
  table), instead of 3.1.0. Pin it to 3.1.0 to prevent drift on rebuild.
  Related to: fccn/nau-technical#1178

## [1.6.2] - 2026-12-07

### Fixed

- 🐛(ap) anchor the Open edX course key redirect pattern
  Related to: fccn/nau-technical#1178

## [1.6.1] - 2026-10-20

### Fixed

- 🐛(ap) never overwrite a course run `resource_link` on sync
  The Open edX sync builds the resource link from the course key as it
  received it, whose casing can differ from the canonical one (e.g. a learner
  enrolling through a link typed `+iBPC+` for the course `+IBPC+`). MySQL
  matches the link case-insensitively, so the sync updated the existing run
  and silently reverted any manual correction of the link to the wrong
  casing. Add `resource_link` to `COURSE_RUN_SYNC_NO_UPDATE_FIELDS` so the
  link, which is only the key to find the run, is never rewritten.
  Related to: fccn/nau-technical#1090

## [1.6.0] - 2026-09-20

### Changed

- ⬆️(ap) upgrade richie to v3.5.1
- ⬆️(ap) align webpack with richie 3.5.1 (5.109.2) to avoid a duplicated
  webpack install breaking the frontend build
- ♻️(ap) use upstream `JS_NEXT_URL` LMS backend setting (`EDX_JS_NEXT_URL`)
  to send `next=richie-ap` on login/register instead of overriding the
  `openedx-hawthorn` frontend API module

### Removed

- 🔥(ap) remove `custom-openedx-hawthorn.ts` frontend override

## [1.5.3] - 2026-09-02

### Fixed

- 📌(ap) pin django-formtools version
  richie leaves django-formtools as an unpinned transitive dependency, so
  a fresh image build can silently resolve a newer version with a breaking
  regression (django-formtools 2.6.1 changed get_form_list() caching
  behaviour, breaking the CMS wizard used to create blog posts and other
  pages with TypeError: BaseForm.__init__() got an unexpected keyword
  argument 'wizard_user'). Pin to the version already fixed upstream by
  richie (django-formtools<2.6, see openfun/richie#9a84bc4) to prevent
  future drift on rebuild.
- 🐛(ap) stop disallowing crawling of parameterized URLs in robots.txt
  The `Disallow: *?*` rule added for fccn/nau-technical#991 conflicted with
  the self-referencing canonical tag strategy added for
  fccn/nau-technical#993: Google explicitly recommends against using
  robots.txt for canonicalization, since a page can still get indexed (e.g.
  via an external link, such as a social media post linking a paginated
  URL) without ever being crawled to read its canonical tag - which
  prevents consolidating that page's link signals onto the clean URL,
  instead of achieving that consolidation as intended. The canonical tag
  alone already fully handles duplicate-content consolidation for these
  URLs, so revert the robots.txt rule and rely on canonical only.

## [1.5.2] - 2026-08-21

### Fixed

- 📌(ap) pin Django and djangocms-link versions
  richie leaves Django and djangocms-link as unpinned transitive
  dependencies, so a fresh image build can silently resolve a newer
  djangocms-link with a breaking DB migration (5.2.0 renamed the
  Link.target column to link_target). Pin both to the versions
  currently deployed and already migrated (Django 4.2.30,
  djangocms-link 5.1.1) to prevent future drift on rebuild.

## [1.5.1] - 2026-08-20

### Fixed

- 🐛(ap) cache sitemap.xml response to avoid crawler timeouts
  The sitemap.xml endpoint was rebuilt from the database on every request,
  which was slow enough to make search engine crawlers time out. Wrap the
  view with Django's cache_page (configurable via SITEMAP_CACHE_TIMEOUT,
  defaults to 24h) so it is served instantly after the first request.
- 🐛(ap) serve https:// URLs in sitemap.xml and robots.txt behind the proxy
  The app sits behind a reverse proxy that terminates TLS and forwards plain
  HTTP, so request.is_secure() always evaluated to False. Configure
  SECURE_PROXY_SSL_HEADER so the sitemap's <loc> entries and the robots.txt
  "Sitemap:" line correctly advertise https:// instead of http://.
- 🐛(ap) disallow crawling of parameterized URLs in robots.txt
  Query-string URLs (pagination on detail pages, client-side search filters,
  tracking params...) are not unique indexable content; all real content
  already lives at clean, path-based URLs covered by the sitemap. Add
  `Disallow: *?*` to reduce crawl budget waste and duplicate content
  discovery.
- 🐛(ap) add self-referencing canonical tag to every indexable page
  Pages had no canonical tag, risking duplicate-content signals across
  paginated, filtered and query-string URL variants. Add a self-referencing
  `<link rel="canonical">` (built from the same https-aware SITE.web_url used
  by the sitemap/robots.txt fixes) pointing to the clean, absolute URL of the
  current page, with query strings excluded so pagination/search-filter
  variants consolidate onto the canonical page.

## [1.5.0] - 2026-05-15

### Changed

- 💥(ap) upgrade ap site with Richie v3.4.0
  Upgrade the ap site with the coockiecutter
  latest upstream version. All the packages
  including richie version.
- 💥(ap) revert to use official NGINX image
  Revert to use again the official NGINX docker image.
  Also upgrade to latest stable release.
- 🔨(deps) add missing pbr dev dependency for bandit
- 🐛(deps) upgrade raincoat to 1.2.4 for Python 3.11 compatibility
- 💄(course) change heading font size on course page
- ⬆️(deps) update python dependencies

### Fixed

- 🐛(frontend) backport improve error handling for enrollment
- 📌(deps) pin front dependencies
- 🐛(ap) fix course page rendering
- 💄(ap) fix social network logo
  Replace the image that is shown by default when sharing
  the homepage of AP site to a social network.

### Added

- ✨(profile) add optional gamma dashboard menu items
  Add Performance and Leaderboard menu items to user profile dropdown.
  Both are disabled by default and can be enabled via environment variables
  AUTHENTICATION_PROFILE_URL_PERFORMANCE_ENABLED and
  AUTHENTICATION_PROFILE_URL_LEADERBOARD_ENABLED respectively.

## [1.4.0] - 2026-01-08

### Added

-💄(ap) changed how the course availability is displayed

### Fixed

- 💚(circleci) check-changes job fix and redis image update 
    - Fix CI pipeline by correcting branch reference to origin/master
    - Updated the redis images from bitnami to fundocker

## [1.3.0] - 2025-07-02

### Changed

- 🔥(video) remove lazy load video player
- ⬆️(ap) upgrade dependencies
- 🔧(ap) update settings w/ site cookiecutter
- ⚰️(maintenance) remove maintenance functionality
- ⬆️(ap) upgrade richie to v3.1.2

### Fixed

- 🐛(ap) added homepage logo link to the header

## [1.2.1] - 2025-04-16

### Fixed

- 💚(ap) adjust CI build

## [1.2.0] - 2025-04-16

### Changed

- ⬆️(ap) upgrade richie to v3.0.0

## [1.1.1] - 2025-04-01

### Fixed

- 🐛(ap) adjusted login redirect
  Override backend authentication to adjust the 
  login redirect 

## [1.1.0] - 2025-03-21

### Added

- 🔧(ap) add media S3 default ACL to `public-read`
- 🔧(ap) allow to configure Django Storages from environment `DJANGO_STORAGES`
- ✨(ap) added features to meet the first release requirements
  Changed logo image
  Removed english language and leave only portuguese
  Set the missing variable `RICHIE_FILTERS_PRESENTATION`
  to have the filters working

### Changed
- Updated the favicon and apple touch icon variants
- ⬆️(ap) upgrade richie to v3.0.0

## [1.0.0] - 2025-03-06

### Added 

- 🎉(ap) started the site ap_nau

### Changed

- 🚧(ap) added search filters to ap_nau
- 💄(ap) updated branding and colors for ap_nau
- 🚧(ap) added demo-site command to support multilingual generation
- 🔥(templates) removed custom parameter page_url in the template
- 👷(ap) added ci build for ap site
- 🚚(ap) renamed the site name from ap_nau to ap
- ✨(ap) define search filters
