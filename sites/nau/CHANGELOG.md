# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic
Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [2.3.7] - 2026-12-28

### Changed

- ⚡️(nau) skip needless cache clears on course run sync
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
- ⚡️(nau) compute the best course run once per course instance
  `Course.best_course_run` ran a query on every access, and the course glimpse
  evaluated it about 20 times per course. Rendering a programme page with 24
  courses ran 2,168 queries, 696 of them on the course run table; now 1,424
  and 96. The result is kept on the course instance (one request), with a patch
  applied only on the Richie version it was written for (3.5.1).
  Related to: fccn/nau-technical#1221

## [2.3.6] - 2026-12-18

### Changed

- ⚡️(nau) cache the compiled templates in production
  The `loaders` option set in the base settings disables Django's default
  cached template loader, so every render read and compiled the templates
  again. A page that is not in the CMS page cache (a programme page with
  24 course glimpses takes 3 to 8 s) now spends less time rendering.
  Related to: fccn/nau-technical#1221

## [2.3.5] - 2026-12-15

### Fixed

- 🐛(nau) define the search cache
  Richie 3.2 clears the `search` cache when a course run is synchronized.
  Without it, `POST /api/v1.0/course-runs-sync/` failed with
  `InvalidCacheBackendError: The connection 'search' doesn't exist.`
  (HTTP 500, logged after an internal `KeyError: 'search'`) after the CMS
  page cache was already invalidated, and the remaining course runs of the
  request were not synchronized.
  Related to: fccn/nau-technical#1221

## [2.3.4] - 2026-12-09

### Fixed

- 🐛(nau) accept an empty session in the Open edX course key redirect
  Related to: fccn/nau-technical#1203

## [2.3.3] - 2026-12-07

### Fixed

- 📌(nau) pin djangocms-video version
  richie leaves djangocms-video as an unpinned transitive dependency, so a
  fresh image build resolved 3.2.0, which adds database migrations
  0012-0014 (`autoplay` and `show_controls` columns, `HlsStreamSource`
  table), instead of 3.1.0. Pin it to 3.1.0 to prevent drift on rebuild.
  Related to: fccn/nau-technical#1178

## [2.3.2] - 2026-12-07

### Fixed

- 🐛(nau) anchor the Open edX course key redirect pattern
  Related to: fccn/nau-technical#1178

## [2.3.1] - 2026-10-20

### Fixed

- 🐛(nau) never overwrite a course run `resource_link` on sync
  The Open edX sync builds the resource link from the course key as it
  received it, whose casing can differ from the canonical one (e.g. a learner
  enrolling through a link typed `+iBPC+` for the course `+IBPC+`). MySQL
  matches the link case-insensitively, so the sync updated the existing run
  and silently reverted any manual correction of the link to the wrong
  casing. Add `resource_link` to `COURSE_RUN_SYNC_NO_UPDATE_FIELDS` so the
  link, which is only the key to find the run, is never rewritten.
  Related to: fccn/nau-technical#1090

## [2.3.0] - 2026-09-20

### Changed

- ⬆️(nau) upgrade richie to v3.5.1
- ⬆️(nau) align webpack with richie 3.5.1 (5.109.2) to avoid a duplicated
  webpack install breaking the frontend build
- ✨(nau) add upstream `JS_NEXT_URL` LMS backend setting (`EDX_JS_NEXT_URL`),
  defaulting to `richie-nau`, to make the login/register redirect multisite
  aware

## [2.2.3] - 2026-09-02

### Fixed

- 📌(nau) pin django-formtools version
  richie leaves django-formtools as an unpinned transitive dependency, so
  a fresh image build can silently resolve a newer version with a breaking
  regression (django-formtools 2.6.1 changed get_form_list() caching
  behaviour, breaking the CMS wizard used to create blog posts and other
  pages with TypeError: BaseForm.__init__() got an unexpected keyword
  argument 'wizard_user'). Pin to the version already fixed upstream by
  richie (django-formtools<2.6, see openfun/richie#9a84bc4) to prevent
  future drift on rebuild.
- 🐛(nau) stop disallowing crawling of parameterized URLs in robots.txt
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

## [2.2.2] - 2026-08-21

### Fixed

- 📌(nau) pin Django and djangocms-link versions
  richie leaves Django and djangocms-link as unpinned transitive
  dependencies, so a fresh image build can silently resolve a newer
  djangocms-link with a breaking DB migration (5.2.0 renamed the
  Link.target column to link_target). Pin both to the versions
  currently deployed and already migrated (Django 4.2.30,
  djangocms-link 5.1.1) to prevent future drift on rebuild.

## [2.2.1] - 2026-08-20

### Fixed

- 🐛(nau) cache sitemap.xml response to avoid crawler timeouts
  The sitemap.xml endpoint was rebuilt from the database on every request,
  which was slow enough to make search engine crawlers time out. Wrap the
  view with Django's cache_page (configurable via SITEMAP_CACHE_TIMEOUT,
  defaults to 24h) so it is served instantly after the first request.
- 🐛(nau) serve https:// URLs in sitemap.xml and robots.txt behind the proxy
  The app sits behind a reverse proxy that terminates TLS and forwards plain
  HTTP, so request.is_secure() always evaluated to False. Configure
  SECURE_PROXY_SSL_HEADER so the sitemap's <loc> entries and the robots.txt
  "Sitemap:" line correctly advertise https:// instead of http://.
- 🐛(nau) disallow crawling of parameterized URLs in robots.txt
  Query-string URLs (pagination on detail pages, client-side search filters,
  tracking params...) are not unique indexable content; all real content
  already lives at clean, path-based URLs covered by the sitemap. Add
  `Disallow: *?*` to reduce crawl budget waste and duplicate content
  discovery.
- 🐛(nau) add self-referencing canonical tag to every indexable page
  Pages had no canonical tag, risking duplicate-content signals across
  paginated, filtered and query-string URL variants. Add a self-referencing
  `<link rel="canonical">` (built from the same https-aware SITE.web_url used
  by the sitemap/robots.txt fixes) pointing to the clean, absolute URL of the
  current page, with query strings excluded so pagination/search-filter
  variants consolidate onto the canonical page.
- 🐛(nau) use region-qualified "pt-PT" hreflang value for Portuguese pages
  Override richie's hreflang.html to emit `hreflang="pt-PT"` instead of the
  bare "pt" for the Portuguese alternate-language link, matching the format
  requested for search engines. Only the hreflang attribute value changes -
  the URL itself still uses the existing "/pt/..." prefix, so no links break.
  "en" is left unqualified as no region-specific requirement was given for it.

## [2.2.0] - 2026-05-15

### Changed

- 💥(nau) upgrade nau site to Richie v3.4.0
  Upgrade the nau site with the cookiecutter
  latest upstream version. All the packages
  including richie version.
- 💥(nau) revert to use official NGINX image
  Revert to use again the official NGINX docker image.
  Also upgrade to latest stable release.
- 🔨(deps) add missing pbr dev dependency for bandit
- 🐛(deps) upgrade raincoat to 1.2.4 for Python 3.11 compatibility
- 💄(course) change heading font size on course page
- 💄(social) change social networks share logo
- ⬆️(deps) update python dependencies

### Added

- ✨(nau) add slider plugin
- ✨(profile) add optional gamma dashboard menu items
  Add Performance and Leaderboard menu items to user profile dropdown.
  Both are disabled by default and can be enabled via environment variables
  AUTHENTICATION_PROFILE_URL_PERFORMANCE_ENABLED and
  AUTHENTICATION_PROFILE_URL_LEADERBOARD_ENABLED respectively.

### Fixed

- 📌(deps) pin front dependencies
  Add yarn resolution to force lru-cache to version 6.0.0 to fix
  Babel build errors in CircleCI caused by incompatible lru-cache v7+ API.
- 🐛(nau) fix footer logos vertical separation styles
- 🐛(nau) fix program detail page padding
- 🩹(nau) tweak side padding on mobile devices
- 🩹(nau) tweak hero and section styles

## [2.1.0] - 2025-05-02

### Fixed

- 🐛(nau) fix large banner breakpoints
- 🩹(nau) tweak styles on course detail page
- 🩹(nau) tweak styles on program detail page

### Changed

- ♻(cunningham) refactor cunningham configuration file

## [2.0.0] - 2025-04-29

### Added

- ✨(courses) script to extract courses data as csv format
- 🧱(site-factory) added sites creation functionality
- 🔧(nau) allow to configure Django Storages from environment `DJANGO_STORAGES`
- 🔧(nau) add media S3 default ACL to `public-read`
- ♿️(styles) add external link styles for accessibility

### Fixed

- 🐛(rdfa) fix RDFa Course errors on Google Search Console
- 🌐(i18n) review exiting force translations

### Changed

- ⬆️(nau) upgrade richie to v2.32.0
- ⚰️(setttings) remove unused setting
- 💄(menu) on Portuguese language changed from Meus cursos to Painel de Cursos
- 💄(menu) changed menu items positions in accordance with lms
- ♿️(styles) remove extra h1 from blogpost
- ♿️(styles) add underline to icons
- ♿️(styles) set default font to 16px
- ♿️(styles) set footer link spacing to 44px height
- ♿️(styles) improve heading spacing in blogpost
- ⬆️(nau) upgrade richie to v3.0.0
- 🔥(video) remove lazy load video player
- 💄(rebranding) change NAU logo and styles for a rebrand of NAU
- ⚰️(maintenance) remove maintenance functionality
- ✅(social) fix social share image test
- ⬆️(nau) upgrade dependencies

## [1.28.0] - 2024-06-21

### Fixed

- 🐛(storage) fix missing staticfiles.json after collectstatic

### Changed

- ⚡️(assets) static assets only on nginx image.
  Remove option of deliver static assets from application
  docker image, to be more compatible with Richie upstream.
  Consequence is lower the app docker image size.
  The awscli was moved to nginx.

## [1.27.0] - 2024-06-19

### Changed

- 💚(circleci) upgrade circleci build
- 👷(docker) upgrade nodejs and python
- ⬆️(nau) upgrade richie to v2.28.0
- 💄(footer) refactor footer logos placeholder
- 💄(header) update nau fccn logo

### Fixed

- 🚨(pylint) fix pylint errors on the backend

### Added

- ✨(redirect) add new redirects to course and org

## [1.26.0] - 2024-05-29

### Added

- ⚡️(s3) add the CDNManifestStaticFilesStorage from Richie cookiecutter
  so we can use static assets from S3 Bucket like a CDN.

### Fixed

- 🌐(i18n) override translations to remove "Richie news" from blogpost badges

## [1.25.0] - 2024-05-13

### Changed

- 👷(s3) replace s3cmd with awscli, that is more speedy

## [1.24.0] - 2024-05-10

### Added

- ✨(redirect) add course redirect and joainie urls
- 👷(s3) install s3cmd to send static assets to compatible S3 compatible bucket

### Fixed

- 🔨(dev) update development environment variables from openfun.
  Copy the development environment variables from openfun.
  Configure to use a dummy LMS, to show LMS integration component.

## [1.23.0] - 2024-04-24

### Fixed

- 🔧(sentry) ignore dockerflow request.summary logger
- 🔊(log) remove request.summary logger
- 🗑️(jenkins) remove unnecessary jenkinsfile

### Added

- 🩺(kubernetes) liveness checks

## [1.22.0] - 2024-04-10

### Added

- 🩹(social) add default open graph image for social share of homepage page
- 🔧(sentry) additional Sentry settings
- 📌(plugins) add django_snippet for HTML inputs

### Changed

- 🔥(thirdparty) remove initializer code for third party services

### Fixed

- 📌(backend) pin django-cms to version less than 4
- 💚(circleci) fix docker-compose duplicate user key

## [1.21.0] - 2023-12-06

### Added

- ⚡️(html) improve performance by hint browsers to pre-connect to CDN or S3

### Changed

- 👷(dependabot) remove dependabot
- 💄(ui) refactor hero section
- 💄(ui) comment out instagram link on the footer
- 💄(ui) replace twitter with instagram on the footer
- 💄(course_glimpse) show course glimpse footer
- ⚡️(video) improve player button visibility
- 🍱(fonts) remove google fonts and replace them for local assets for performance
- ⬆️(nau) upgrade richie to v2.24.1
- ✨(seo) remove django-check-seo
- ⬆️(nginx) upgrade nginx to latest stable release 1.24.0
- ⚡️(chatbot) lazy load chatbot js
- ⚡️(video) lazy load embed video player
- 💚(circleci) upgrade circleci build
- ⬆️(frontend) upgrade frontend dev dependencies

### Fixed

- ♿️(footer) improve accessibility in NAU footer logo with a link to homepage.

## [1.20.1] - 2023-06-05

### Fixed

- 🐛(language) fix language name on course page

## [1.20.0] - 2023-04-21

### Fixed

- 🐛(search) fix redirect for the search course page.
  After the upgrade of django-cms v3.11.2 we can enable
  `CMS_REDIRECT_PRESERVE_QUERY_PARAMS` setting that fix the redirect of
  the parent courses page isn't the same of the course search.

### Changed

- ⬆️(nau) upgrade richie to v2.22.0
- ⬆️(dependencies) upgrade frontend dependencies
- ⬆️(dependencies) upgrade python dependencies

## [1.19.1] - 2023-03-23

### Fixed

- ⏪️(web_analytics) removed web analytics google tag manager custom code

## [1.19.0] - 2023-03-23

### Added

- ✅(jest) add jest tests to site factory
- ✨(api) update openedx-adapter adapter
- ✨(seo) add django-check-seo

### Changed

- ⬆️(nau) upgrade richie to v2.21.0
- ⬆️(nau) upgrade python dev dependencies
- 📈(web_analytics) upgraded web analytics django settings
- ⏪️(web_analytics) removed web analytics custom code
- ⏪️(openedx) removed richie frontend override of the openedx lms api
  integration.

### Fixed

- ⬆️(search) allow to configure multiple elastic search instances

## [1.18.0] - 2023-01-23

### Added

- 📈(web_analytics) add Google Tag Manager deploy per environment configuration
- ✨(cookies) make cookie bar optional, to activate it use COOKIE_BAR setting.
- 📈(web_analytics) add custom dimensions to NAU custom Google Tag Manager.

### Fixed

- 🐛(gitmoji) fix git lint with emoji

### Changed

- 💄(footer) Increase the size of the white part of footer where
some logos are put.

## [1.17.0] - 2022-11-11

### Added

- ✨(header) add maintenance message on header if setting
  `MAINTENANCE_HEADER_MSG` is true

### Changed

- ⬆️(nau) upgrade richie to v2.17.0
- 👷(docker) add app `nauedu/nau` docker image with static assets.
  The nauedu/nau docker image will start to have static assets,
  to improve rolling deploy of the static assets.
  We will stop use the `nauedu/nau-nginx` docker image and use the
  newer dynamic built nginx image.
  This newer nginx image will have the static assets from both 
  current/older and new releases, so the user don't view a missing css
  during the rolling deploy.

## [1.16.0] - 2022-10-25

### Changed

- ⬆️(nginx) upgrade nginx to latest stable release 1.22.1
- ⬆️(nau) upgrade richie to v2.16.0

## [1.15.0] - 2022-10-25

### Added

- 🔧(language) add django language settings that allows to configure language
  cookies differently, so we can share it with the open edx.

### Changed

- 💄(template) help url on header menu
- 💄(template) remove category tag icon

### Fixed

- 🌐(i18n) fix share course mailto references Richie instead of NAU
- 🐛(cache) limit the cache ttl for course pages based on course run dates
- 🐛(scss) enroll button is not clickable on small width screens
- 🐛(scss) persons category tags have the wrong hover color
- 🐛(scss) fix issues with background on icon tag

## [1.14.1] - 2022-09-01

### Fixed

- ➕(dependencies) add pip requests package for open edx lms backend.

## [1.14.0] - 2022-09-01

### Changed

- 💄(scss) clear person detail subheader whitespace
- 🐛(scss) fix border-radius in cutting the corners of entity logos
- 🐛(scss) fix issues with category tag rendering
- 🔨(frontend) add package.json ts build output dir
- ⬆️(nau) upgrade richie to v2.15.1
- ♻️(scss) refactor scss code

### Added

- ✨(googletagmanager) add Google Tag Manager to nau site without using
  Richie upstream Web Analytics.
- 🔧(rolling_deploy) Enable the deliver of the static asset files like css,
  images, fonts, etc. Nginx will also deliver this files, but during rolling
  deploy, the nginx could have one version of the files and the app still
  running a different version.

## [1.13.0] - 2022-06-28

### Changed

- 💄(logo) add by fccn on nau logo
- ⬆️(nau) upgrade richie to v2.15.0
- upgrade node to v16

## [1.12.0] - 2022-05-24

### Added

- ✨(chatbot) add course parameter to chatbot widget

## [1.11.0] - 2022-05-18

### Added

- ✨(chatbot) add chatbot widget if the setting `CHATBOT_WIDGET_JS_URL`
  is defined.

## [1.10.0] - 2022-04-20

### Changed

- 🐛(cookies) fix cookie policy link

## [1.9.0] - 2022-04-20

### Changed

- ⬆️(richie) upgrade richie to v2.14.1

## [1.8.0] - 2022-04-05

### Changed

- ⬆️(richie) upgrade richie to v2.14.0
- ⚰️(course_detail) remove overridden blocks on course detail template.
  The specific code have been moved, improved and superseded by uptream.
- 🔧(jira) configure Jira Service Desk widget on local development

### Fixed

- ⬆️(richie) fix frontend upgrade

## [1.7.0] - 2022-03-29

### Changed

- ⬆️(dependencies) upgrade dependencies

## [1.6.0] - 2022-03-29

### Fixed

- 💄(course_detail) fix title size and color of plan and organization
- 💚(circleci) fix circleci check configuration step
- 🌐(i18n) fix missing translations

### Changed

- 🐛(cache) lower page content cache from 1 day to 30 minutes

## [1.5.0] - 2022-03-14

### Fixed

- 💄(course_detail) remove excessive text in "What you'll learn"
- 🐛(css) fix blog category tags text color
- 💄(css) fix check mark color when course skills contains a list of items

### Changed

- 💄(course_detail) higher enroll button.
  Move enroll button for open to enroll course runs to be higher on the
  screen. For a single open course run the enroll button is visible on
  the right using a desktop viewport. If using mobile at 
  least it will be visible for simple swipe instead of scrolling
  to the button of the screen.
- ⬆️(richie) upgrade richie to v2.13.0
- ⬆️(search) upgrade elastic search to 7.17.0

## [1.4.0] - 2022-02-14

### Changed

- 💄(header) preserve the order of the components language change combo box, 
  login and register buttons, so they have the same presentation as the LMS.

## [1.3.0] - 2022-02-11

### Added

- ✨(404) add arquivo404 js to 404 page on Richie
- ✨(tracking) add facebook pixel tracking code

### Fixed

- 🐛(search) fix header and home search component
- 🌐(i18n) translate missing string

### Changed

- 💄(course_glimpse) rework course glimpse cards
- 🌐(i18n) change translations of 'Persons' and 'First session' for PT and EN.
- ⬆️(dependencies) upgrade frontend dependencies
- ⬆️(python) upgrade python to 3.10
- ⬆️(dependencies) upgrade python dependencies
- ⬆️(richie) upgrade richie to 2.12.0
- ✅(jira) add jira service desk test
- ♻️(styles) clean unused values in theme.scss
- 💄(footer) fix link hover color
- ♻️(styles) refactor style to reflect merge maps
- 💄(search-input) header search bar theme improvements
- 💄(category-glimpse) category glimpse rendering and background fix
- 💄(reboot) default link color and menu selected fix

## [1.2.0] - 2021-12-07

### Changed

- ⬆️(upgrade) upgrade frontend js libraries

### Added

- ♻️(styles) add extras to styles

### Fixed

- 💚(ci) fix circleci builds
- 💄(blogpost glimpse) correct the cover colo

## [1.1.0] - 2021-11-05

### Changed

- ⬆️(richie) upgrade richie to 2.9.1

### Fixed

-💄(styles) fix header styles and hero background

## [1.0.2] - 2021-11-03

### Fixed

- 🌐(language) revert change default language to pt

## [1.0.1] - 2021-11-03

### Fixed

- 🐛(upgrade) fix richie upgrade

## [1.0.0] - 2021-11-02

### Added

- 🍱(icon) add nau icons
- 💄(hero) new styles for nau hero
- 💚(jenkins) jenkins build jobs to build node
- 🌐(footer) localize footer
- 🚨(linter) run linters

### Fixed
- 💄(header) fix header menu render issues
- 💄(header) fix blue underline on main menu
- ➖(jquery) remove jquery JS
- 💄(courses) remove contact us button

### Changed
- ⬆️(richie) upgrade richie to 2.9.0
- 🌐(language) change default language to pt
- 🎨(footer) change newsletter link to be relative
- 🩹(footer) change footer social network links

## [0.3.1] - 2021-10-11

### Fixed

- ⬆️(upgrade) fix upgrade richie frontend

## [0.3.0] - 2021-10-11

### Fixed

- ⬆️(upgrade) upgrade richie frontend

### Changed

- 💄(pages) change page header colors

## [0.2.0] - 2021-10-11

### Changed

- 💄(footer) add max-height to entity logos
- 💄(fonts) replace fonts for NAU alternatives
- 💄(colors) add NAU colors to the palette
- 💄(footer) simplify footer styles
- 🔍️(seo) robots.txt delived by richie
- 💄(footer) add footer overrides
- ✨(support) add jira service desk support widget
- 📈(cookie) add cookie message
- 📈(web_analytics) add settings for web analytics
- 🔨(dev cache) remove cache during development
- 🩹(setup) fix metadata name
- 💄(frontend) add template to override style
- ⬆️(richie) Upgrade richie GN-622
- 🌐(translations) fix translation
- 🔧(settings) add course run sync config
- 💚(jenkins) stop build containers
- 💚(nginx) use nginx official docker image
- ⬆️(nginx) upgrade nginx to 1.20.1
- 🛂(edx) delegate authentication to open edX LMS
- 🛂(edx) delegate authentication to open edX LMS
- 🐛(search) add pt lang to search
- 🛂(edx) delegate authentication to open edX LMS
- 🩹(menu) change order of the LMS menu
- 🌐(menu) translate lms menu options to pt-pt
- 🐛(docker) install wait-for-it tool

## [0.1.0] - 2021-07-19

### Added

- Install richie for NAU site
- Configure media storage to use Ceph S3 Bucket
- Add a Gunicort worker abort handler that prints the current stack trace when
  the worker timeout's 
  or blocks on waiting for an external dependency.
- Changed primary action colors from red to NAU blues

## [0.0.1-alpha1] - 2021-07-12

### Changed

- Install richie for NAU

