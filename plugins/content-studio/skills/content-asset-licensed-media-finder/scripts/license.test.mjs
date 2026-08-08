import test from 'node:test';
import assert from 'node:assert/strict';
import {classifyLicense, licenseFlags} from './license.mjs';

test('allows CC0 and first-party stock licenses', () => {
  assert.equal(classifyLicense({license: 'CC0'}), 'usable');
  assert.equal(classifyLicense({license: 'http://creativecommons.org/publicdomain/zero/1.0/'}), 'usable');
  assert.equal(classifyLicense({license: 'Pexels License'}), 'usable');
  assert.equal(classifyLicense({license: 'Pixabay Content License'}), 'usable');
});

test('requires attribution for CC BY', () => {
  assert.equal(classifyLicense({license: 'CC-BY-4.0'}), 'conditional');
  assert.equal(classifyLicense({license: 'Coverr API License', attributionRequired: true}), 'conditional');
  assert.equal(licenseFlags('CC-BY-SA-4.0').attributionRequired, true);
});

test('blocks noncommercial, unknown, and preview-only providers', () => {
  assert.equal(classifyLicense({license: 'CC-BY-NC-4.0'}), 'preview_only');
  assert.equal(classifyLicense({license: 'unknown'}), 'preview_only');
  assert.equal(classifyLicense({provider: 'giphy', license: 'site terms'}), 'preview_only');
});
