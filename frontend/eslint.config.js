/**
 * @fileoverview Set the style rules that Prettier does not cover, after the
 * Google
 * JavaScript Style Guide.
 */

import jsdoc from 'eslint-plugin-jsdoc';

const DOCUMENTED = {
  ArrowFunctionExpression: false,
  ClassDeclaration: true,
  FunctionDeclaration: true,
  MethodDefinition: true,
};

export default [
  jsdoc.configs['flat/recommended-typescript-flavor-error'],
  {
    rules: {
      'camelcase': ['error', {properties: 'never'}],
      'curly': ['error', 'multi-line'],
      'eqeqeq': 'error',
      'no-magic-numbers': [
        'error',
        {enforceConst: true, ignore: [-1, 0, 1, 2], ignoreArrayIndexes: true},
      ],
      'no-unused-vars': 'error',
      'no-var': 'error',
      'prefer-const': 'error',
      // Require a description, typed arguments and a typed return in every
      // function.
      'jsdoc/require-jsdoc': [
        'error',
        {
          contexts: ['Property > FunctionExpression'],
          require: DOCUMENTED,
        },
      ],
      'jsdoc/require-description': [
        'error',
        {contexts: Object.keys(DOCUMENTED).slice(1)},
      ],
      'jsdoc/require-returns': [
        'error',
        {forceRequireReturn: true, checkGetters: true},
      ],
      // Leave the types to `tsc`, which knows them better.
      'jsdoc/no-undefined-types': 'off',
      'jsdoc/reject-any-type': 'off',
      'jsdoc/tag-lines': 'off',
    },
    settings: {
      jsdoc: {tagNamePreference: {file: 'fileoverview', returns: 'return'}},
    },
  },
  {
    // Allow plain numbers in the tests, where they are the examples.
    files: ['tests/**'],
    rules: {'no-magic-numbers': 'off'},
  },
];
