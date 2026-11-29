const { chromium } = require('playwright');
const path = require('node:path');
const fs = require('node:fs');
const demo = require('./demo-data.cjs');

const output = path.resolve(__dirname, '../../docs/screenshots');
const baseUrl = process.env.ALERT_PLATFORM_URL || 'http://127.0.0.1:3000';

const pages = [
    { index: 0, file: 'dashboard.png' },
    { index: 1, file: 'alerts.png' },
    { index: 2, file: 'devices.png' },
    { index: 3, file: 'groups.png' },
    { index: 4, file: 'collaborators.png' }
];

async function main() {
    fs.mkdirSync(output, { recursive: true });

    const browser = await chromium.launch({ headless: true });

    try {
        const context = await browser.newContext({
            viewport: { width: 1440, height: 900 },
            deviceScaleFactor: 2,
            locale: 'fr-FR',
            colorScheme: 'light',
            serviceWorkers: 'block'
        });

        await context.route('**/*', async route => {
            const request = route.request();
            const pathname = new URL(request.url()).pathname;

            if (request.method() !== 'GET') {
                return route.abort();
            }

            const responses = {
                '/auth/me': demo.user,
                '/api/messages': demo.messages,
                '/api/devices': demo.devices,
                '/api/device-groups': demo.groups,
                '/api/users': demo.users
            };

            if (Object.hasOwn(responses, pathname)) {
                return route.fulfill({
                    status: 200,
                    json: responses[pathname]
                });
            }

            const group = pathname.match(/^\/api\/device-groups\/([^/]+)\/devices$/);

            if (group) {
                return route.fulfill({
                    json: demo.devices.filter(d => d.group_id === group[1])
                });
            }

            if (/^\/api\/messages\/[^/]+\/receipts$/.test(pathname)) {
                return route.fulfill({ json: demo.receipts });
            }

            if (/^\/(api|auth)(\/|$)/.test(pathname)) {
                console.warn('Unmocked endpoint: ' + pathname);
                return route.abort();
            }

            if (['document', 'script', 'stylesheet', 'image', 'font'].includes(request.resourceType())) {
                return route.continue();
            }

            return route.abort();
        });

        const page = await context.newPage();

        await page.goto(baseUrl);

        const navigation = page.locator('button.nav-item.nav-button');

        await navigation.nth(4).waitFor({
            state: 'visible',
            timeout: 15000
        });

        console.log('Demo mode active.');

        for (const item of pages) {
            await navigation.nth(item.index).click();
            await page.waitForLoadState('networkidle');
            await page.evaluate(() => document.fonts.ready);
            await page.waitForTimeout(800);

            await page.screenshot({
                path: path.join(output, item.file),
                animations: 'disabled',
                fullPage: false
            });

            console.log('Capture OK : ' + item.file);
        }

        await navigation.nth(1).click();
        await page.locator('.alert-row').first().waitFor();

        async function capture(file) {
            await page.waitForTimeout(800);
            await page.screenshot({
                path: path.join(output, file),
                animations: 'disabled',
                fullPage: false
            });
            console.log('Capture OK : ' + file);
        }

        // Alert creation
        await page.locator('.create-message-button').click();
        await page.locator('#draft-title').fill(demo.messages[0].title);
        await page.locator('#draft-body').fill(demo.messages[0].body);
        await page.locator('#draft-priority').selectOption('urgent');
        await capture('create-alert.png');
        await page.locator('.draft-cancel').click();

        // Delivery tracking
        const published = page.locator('.alert-row').first();
        await published.locator('summary').click();
        await published.getByRole('button', { name: 'Voir le suivi' }).click();
        await page.locator('.receipt-table').waitFor();
        await capture('alert-tracking.png');
        await published.locator('summary').click();

        // Target configuration
        await page.locator('.alert-tabs button').nth(2).click();
        const draft = page.locator('.alert-row').first();
        await draft.locator('summary').click();
        await draft.locator('.targeting-toggle').click();
        await page.locator('.targeting-panel').waitFor();
        await page.getByLabel('Groupes spécifiques', { exact: true }).check();
        await page.locator('.targeting-options input').nth(1).check();
        await page.locator('.targeting-options input').nth(2).check();
        await capture('alert-targeting.png');

        console.log('Screenshots saved: ' + output);
    } finally {
        await browser.close();
    }
}

main().catch(error => {
    console.error(error);
    process.exitCode = 1;
});
