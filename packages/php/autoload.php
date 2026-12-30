<?php

declare(strict_types=1);

/**
 * Minimal PSR-4 autoloader for environments without Composer.
 *
 *     require __DIR__ . '/packages/php/autoload.php';
 */
spl_autoload_register(static function (string $class): void {
    $prefix = 'TrKit\\';
    if (!str_starts_with($class, $prefix)) {
        return;
    }
    $relative = substr($class, strlen($prefix));
    $path = __DIR__ . '/src/' . str_replace('\\', '/', $relative) . '.php';
    if (is_file($path)) {
        require $path;
    }
});
