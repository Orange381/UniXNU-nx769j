import pathlib
p = pathlib.Path('/root/unixnu/UniXNU-NX769J/scripts/build-verified-root.py')
s = p.read_text()

old = """    command, index = [], 0
    arguments = record['arguments']
    while index < len(arguments):
        value = arguments[index]
        if value == record['file']:
            command.append(str(source))
"""
new = """    command, index = [], 0
    arguments = record['arguments']
    # The record comes from a C file (prng_random.c, compiled with -xc), but one of
    # the sources below is C++ (VerifiedBlockPolicy.h uses extern "C", static_assert
    # and nullptr). Keep the record's language only for C sources; let a .cpp source
    # select C++.
    language = 'c++' if source.suffix == '.cpp' else record_language(arguments)
    while index < len(arguments):
        value = arguments[index]
        if value == '-x' and index + 1 < len(arguments):
            command += ['-x', language]
            index += 2
            continue
        if value.startswith('-x') and not value.startswith('-xclang') and value != '-xclang':
            command.append('-x' + language)
            index += 1
            continue
        if value.startswith('-Xclang'):
            pass
        elif value == record['file']:
            command.append(str(source))
"""
assert s.count(old) == 1
s = s.replace(old, new)

helper = '''def record_language(arguments: list[str]) -> str:
    """The language the compile record selected, defaulting to C."""
    for index, value in enumerate(arguments[:-1]):
        if value == '-x':
            return arguments[index + 1]
    for value in arguments:
        if value.startswith('-x') and value not in ('-xclang', '-Xclang'):
            return value[2:] or 'c'
    return 'c'


def command_for('''
assert s.count('def command_for(') == 1
s = s.replace('def command_for(', helper, 1)
p.write_text(s)
print('patched')