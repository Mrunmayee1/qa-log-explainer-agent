# QA Log Explainer Report

- **Log:** `checkout_run.log`
- **Mode:** demo
- **Tests:** 15 total, 4 passed, 10 failed
- **Distinct failure groups:** 8

## 1. `assertion_mismatch` (2 tests)

**Triage:** product_bug | **Confidence:** high | **Source:** demo

**Affected:** `test_checkout_applies_coupon`, `test_checkout_applies_gift_card`

**What happened:** The application returned a value different from what the test expected.

**Likely cause:** Either a genuine behaviour regression or an outdated expectation in the test.

**Next steps:**
- Compare expected vs actual in the detail lines and decide which side is right.
- Check recent changes to the feature under test.
- If the new behaviour is intended, update the test; otherwise raise a defect.

## 2. `network_error` (2 tests)

**Triage:** environment | **Confidence:** high | **Source:** demo

**Affected:** `test_api_get_inventory`, `test_api_reserve_stock`

**What happened:** A network call to a dependency failed.

**Likely cause:** The target service was down, restarting, or unreachable from the test runner.

**Next steps:**
- Check the status of the dependent service at the time of the run.
- Look for other failures at the same timestamps; they likely share a cause.
- Re-run; if it passes, log it as a flaky environment event rather than a product bug.

## 3. `element_not_found` (1 test)

**Triage:** test_issue | **Confidence:** medium | **Source:** demo

**Affected:** `test_profile_update_avatar`

**What happened:** The test could not find a UI element it expected on the page.

**Likely cause:** A selector changed, the page was not fully loaded, or the element is rendered conditionally.

**Next steps:**
- Open the page manually and confirm the selector still matches.
- Replace fixed waits with an explicit wait for the element or a stable state.
- Check recent UI changes in the area under test.

## 4. `element_not_found` (1 test)

**Triage:** test_issue | **Confidence:** high | **Source:** demo

**Affected:** `test_orders_page_lists_history`

**What happened:** The test could not find a UI element it expected on the page.

**Likely cause:** A selector changed, the page was not fully loaded, or the element is rendered conditionally.

**Next steps:**
- Open the page manually and confirm the selector still matches.
- Replace fixed waits with an explicit wait for the element or a stable state.
- Check recent UI changes in the area under test.

## 5. `auth_failure` (1 test)

**Triage:** environment | **Confidence:** high | **Source:** demo

**Affected:** `test_admin_export_report`

**What happened:** The request was rejected for authentication or permission reasons.

**Likely cause:** An expired token, a rotated credential, or a test account missing the required role.

**Next steps:**
- Confirm the test account and its permissions exist in this environment.
- Check whether the token/credential was rotated or has a short expiry.
- Re-run one failing test in isolation to rule out shared-session issues.

## 6. `test_data` (1 test)

**Triage:** test_issue | **Confidence:** high | **Source:** demo

**Affected:** `test_register_new_user`

**What happened:** The test failed because of the state of its test data.

**Likely cause:** Data left over from an earlier run, or a fixture the test assumed already existed.

**Next steps:**
- Check whether the test cleans up after itself.
- Use unique generated data per run instead of fixed identifiers.
- Reset the test data set and re-run.

## 7. `environment_config` (1 test)

**Triage:** environment | **Confidence:** high | **Source:** demo

**Affected:** `test_reporting_snapshot`

**What happened:** The test run was missing configuration, a dependency, or a file.

**Likely cause:** The runner environment is not set up the way the test expects.

**Next steps:**
- Compare the runner's installed packages and env vars with a known-good run.
- Check whether a recent pipeline or image change altered the setup.

## 8. `unknown` (1 test)

**Triage:** needs_investigation | **Confidence:** low | **Source:** demo

**Affected:** `test_wishlist_share_link`

**What happened:** The failure did not match any known pattern.

**Likely cause:** Not enough information in the log to say.

**Next steps:**
- Read the full stack trace and the lines logged just before the failure.
- Re-run the test alone to see whether it is reproducible.

_Explanations are a starting point for triage, not a verdict. Verify before filing defects._
