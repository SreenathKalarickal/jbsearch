from __future__ import annotations

import asyncio
from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable

from playwright.async_api import Page, async_playwright, TimeoutError as PWTimeout

from jb_search.models import ResumeProfile, WorkdayCredentials


class WorkdayStep(Enum):
    CHECKING_ACCOUNT = auto()
    LOGGING_IN = auto()
    CREATING_ACCOUNT = auto()
    FILLING_FORM = auto()
    AWAITING_APPROVAL = auto()
    SUBMITTING = auto()
    DONE = auto()
    FAILED = auto()


@dataclass
class WorkdayProgress:
    step: WorkdayStep
    message: str


async def _account_exists(page: Page, email: str) -> bool:
    """Enter email on sign-in page and detect whether account exists."""
    try:
        # Most Workday portals show a sign-in form with an email field first
        await page.wait_for_selector("input[type='email'], input[name='email'], input[name='username']", timeout=10000)
        email_input = page.locator("input[type='email'], input[name='email'], input[name='username']").first
        await email_input.fill(email)

        # Click "Next" or "Continue" button
        next_btn = page.locator("button:has-text('Next'), button:has-text('Continue'), button:has-text('Sign In')")
        await next_btn.first.click()
        await page.wait_for_timeout(2000)

        # Check for "no account" indicators
        page_content = (await page.content()).lower()
        no_account_signals = [
            "no account found",
            "account does not exist",
            "couldn't find",
            "not registered",
            "create an account",
            "sign up",
        ]
        if any(signal in page_content for signal in no_account_signals):
            return False

        # Password field appearing means account exists
        try:
            await page.wait_for_selector("input[type='password']", timeout=3000)
            return True
        except PWTimeout:
            return False

    except PWTimeout:
        return False


async def _login(page: Page, email: str, password: str) -> bool:
    try:
        pwd_input = page.locator("input[type='password']").first
        await pwd_input.fill(password)
        sign_in_btn = page.locator("button:has-text('Sign In'), button[type='submit']").first
        await sign_in_btn.click()
        await page.wait_for_timeout(3000)

        # Detect login failure
        content = (await page.content()).lower()
        if "incorrect password" in content or "invalid credentials" in content:
            return False
        return True
    except PWTimeout:
        return False


async def _create_account(page: Page, creds: WorkdayCredentials, profile: ResumeProfile) -> bool:
    try:
        # Navigate to create account link
        create_link = page.locator("a:has-text('Create Account'), a:has-text('Sign Up'), button:has-text('Create Account')")
        await create_link.first.click()
        await page.wait_for_timeout(2000)

        # Fill registration form
        for selector, value in [
            ("input[name='email'], input[type='email']", creds.username),
            ("input[name='firstName'], input[placeholder*='First']", profile.name.split()[0]),
            ("input[name='lastName'], input[placeholder*='Last']", profile.name.split()[-1] if len(profile.name.split()) > 1 else ""),
            ("input[name='phone'], input[placeholder*='Phone']", profile.phone),
            ("input[name='password'], input[type='password']:first-of-type", creds.password.get_secret_value()),
            ("input[name='confirmPassword'], input[type='password']:last-of-type", creds.password.get_secret_value()),
        ]:
            try:
                el = page.locator(selector).first
                if await el.is_visible():
                    await el.fill(value)
            except Exception:
                pass

        submit_btn = page.locator("button[type='submit'], button:has-text('Create'), button:has-text('Register')").first
        await submit_btn.click()
        await page.wait_for_timeout(3000)
        return True
    except Exception:
        return False


async def _fill_application(page: Page, profile: ResumeProfile, resume_path: str) -> dict:
    """Fill Workday application form fields. Returns dict of what was filled."""
    filled: dict[str, str] = {}

    field_map = {
        "input[name*='firstName'], input[placeholder*='First Name']": ("First Name", profile.name.split()[0]),
        "input[name*='lastName'], input[placeholder*='Last Name']": ("Last Name", profile.name.split()[-1] if len(profile.name.split()) > 1 else ""),
        "input[name*='email'], input[type='email']": ("Email", profile.email),
        "input[name*='phone'], input[placeholder*='Phone']": ("Phone", profile.phone),
    }

    for selector, (label, value) in field_map.items():
        try:
            el = page.locator(selector).first
            if await el.is_visible() and value:
                await el.fill(value)
                filled[label] = value
        except Exception:
            pass

    # Upload resume
    if resume_path:
        try:
            file_input = page.locator("input[type='file']").first
            if await file_input.is_visible():
                await file_input.set_input_files(resume_path)
                filled["Resume"] = resume_path
            else:
                # Some Workday portals hide the file input; click the button to reveal
                upload_btn = page.locator("button:has-text('Upload'), button:has-text('Attach')").first
                await upload_btn.click()
                await page.wait_for_timeout(1000)
                file_input = page.locator("input[type='file']").first
                await file_input.set_input_files(resume_path)
                filled["Resume"] = resume_path
        except Exception:
            pass

    return filled


async def _run_workday(
    creds: WorkdayCredentials,
    profile: ResumeProfile,
    resume_path: str,
    on_progress: Callable[[WorkdayProgress], None],
    on_review: Callable[[dict], bool],
) -> bool:
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)  # visible so user can handle MFA
        context = await browser.new_context()
        page = await context.new_page()

        try:
            await page.goto(creds.job_url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(2000)

            # Find and click "Apply" button on job page
            apply_btn = page.locator("button:has-text('Apply'), a:has-text('Apply Now'), button:has-text('Apply Now')").first
            if await apply_btn.is_visible():
                await apply_btn.click()
                await page.wait_for_timeout(2000)

            # Account detection
            on_progress(WorkdayProgress(WorkdayStep.CHECKING_ACCOUNT, f"Checking if account exists for {creds.username}..."))
            exists = await _account_exists(page, creds.username)

            if exists:
                on_progress(WorkdayProgress(WorkdayStep.LOGGING_IN, "Account found — logging in..."))
                success = await _login(page, creds.username, creds.password.get_secret_value())
                if not success:
                    on_progress(WorkdayProgress(WorkdayStep.FAILED, "Login failed — incorrect password."))
                    return False
            else:
                on_progress(WorkdayProgress(WorkdayStep.CREATING_ACCOUNT, "No account found — creating new account..."))
                success = await _create_account(page, creds, profile)
                if not success:
                    on_progress(WorkdayProgress(WorkdayStep.FAILED, "Account creation failed."))
                    return False

            await page.wait_for_timeout(2000)

            on_progress(WorkdayProgress(WorkdayStep.FILLING_FORM, "Filling application form..."))
            filled = await _fill_application(page, profile, resume_path)

            on_progress(WorkdayProgress(WorkdayStep.AWAITING_APPROVAL, "Form filled — waiting for your review..."))
            approved = on_review(filled)

            if not approved:
                on_progress(WorkdayProgress(WorkdayStep.FAILED, "Application cancelled by user."))
                return False

            on_progress(WorkdayProgress(WorkdayStep.SUBMITTING, "Submitting application..."))
            submit_btn = page.locator("button:has-text('Submit'), button[type='submit']").last
            await submit_btn.click()
            await page.wait_for_timeout(3000)

            on_progress(WorkdayProgress(WorkdayStep.DONE, "Application submitted successfully."))
            return True

        except Exception as e:
            on_progress(WorkdayProgress(WorkdayStep.FAILED, f"Error: {e}"))
            return False
        finally:
            await browser.close()


def apply_workday(
    creds: WorkdayCredentials,
    profile: ResumeProfile,
    resume_path: str,
    on_progress: Callable[[WorkdayProgress], None],
    on_review: Callable[[dict], bool],
) -> bool:
    return asyncio.run(_run_workday(creds, profile, resume_path, on_progress, on_review))
