#!/usr/bin/env python3
"""Check the verb data against the rules in docs/DESIGN.md. Exits non-zero on any failure."""

import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERBS_DIR = os.path.join(ROOT, 'src', 'Model', 'verbs')
DEFINITIONS = os.path.join(ROOT, 'src', 'Model', 'Definitions.json')

PERSONS = ['eu', 'ele', 'nós', 'eles']
TENSES = ['presente', 'pretérito perfeito', 'futuro']
MAX_HIGHLIGHTS = 3
PER_PERSON_PER_TENSE = 3
MARKUP = re.compile(r'\[([^\]|]+)(?:\|([^\]]+))?\]')

# (presente, pretérito perfeito, futuro stem); None means use the regular forms
IRREGULAR = {
    'dar': (['dou', 'dá', 'damos', 'dão'], ['dei', 'deu', 'demos', 'deram'], None),
    'dizer': (['digo', 'diz', 'dizemos', 'dizem'], ['disse', 'disse', 'dissemos', 'disseram'], 'dir'),
    'estar': (['estou', 'está', 'estamos', 'estão'], ['estive', 'esteve', 'estivemos', 'estiveram'], None),
    'fazer': (['faço', 'faz', 'fazemos', 'fazem'], ['fiz', 'fez', 'fizemos', 'fizeram'], 'far'),
    'haver': (['hei', 'há', 'havemos', 'hão'], ['houve', 'houve', 'houvemos', 'houveram'], None),
    'ir': (['vou', 'vai', 'vamos', 'vão'], ['fui', 'foi', 'fomos', 'foram'], None),
    'ler': (['leio', 'lê', 'lemos', 'leem'], ['li', 'leu', 'lemos', 'leram'], None),
    'ouvir': (['ouço', 'ouve', 'ouvimos', 'ouvem'], None, None),
    'poder': (['posso', 'pode', 'podemos', 'podem'], ['pude', 'pôde', 'pudemos', 'puderam'], None),
    'querer': (['quero', 'quer', 'queremos', 'querem'], ['quis', 'quis', 'quisemos', 'quiseram'], None),
    'saber': (['sei', 'sabe', 'sabemos', 'sabem'], ['soube', 'soube', 'soubemos', 'souberam'], None),
    'pôr': (['ponho', 'põe', 'pomos', 'põem'], ['pus', 'pôs', 'pusemos', 'puseram'], 'por'),
    'ser': (['sou', 'é', 'somos', 'são'], ['fui', 'foi', 'fomos', 'foram'], None),
    'sair': (['saio', 'sai', 'saímos', 'saem'], ['saí', 'saiu', 'saímos', 'saíram'], None),
    'ter': (['tenho', 'tem', 'temos', 'têm'], ['tive', 'teve', 'tivemos', 'tiveram'], None),
    'trazer': (['trago', 'traz', 'trazemos', 'trazem'], ['trouxe', 'trouxe', 'trouxemos', 'trouxeram'], 'trar'),
    'ver': (['vejo', 'vê', 'vemos', 'veem'], ['vi', 'viu', 'vimos', 'viram'], None),
    'vir': (['venho', 'vem', 'vimos', 'vêm'], ['vim', 'veio', 'viemos', 'vieram'], None),
    'dormir': (['durmo', 'dorme', 'dormimos', 'dormem'], None, None),
    'sentir': (['sinto', 'sente', 'sentimos', 'sentem'], None, None),
    'conferir': (['confiro', 'confere', 'conferimos', 'conferem'], None, None),
    'conseguir': (['consigo', 'consegue', 'conseguimos', 'conseguem'], None, None),
    'perder': (['perco', 'perde', 'perdemos', 'perdem'], None, None),
    'odiar': (['odeio', 'odeia', 'odiamos', 'odeiam'], None, None),
    'subir': (['subo', 'sobe', 'subimos', 'sobem'], None, None),
    'possuir': (['possuo', 'possui', 'possuímos', 'possuem'], ['possuí', 'possuiu', 'possuímos', 'possuíram'], None),
    'concluir': (['concluo', 'conclui', 'concluímos', 'concluem'], ['concluí', 'concluiu', 'concluímos', 'concluíram'], None),
    'diminuir': (['diminuo', 'diminui', 'diminuímos', 'diminuem'], ['diminuí', 'diminuiu', 'diminuímos', 'diminuíram'], None),
}


def regular_forms(verb):
    stem, ending = verb[:-2], verb[-2:]
    if ending == 'ar':
        present = [stem + 'o', stem + 'a', stem + 'amos', stem + 'am']
        past = [stem + 'ei', stem + 'ou', stem + 'amos', stem + 'aram']
        if stem.endswith('c'):
            past[0] = stem[:-1] + 'quei'
        elif stem.endswith('g'):
            past[0] = stem + 'uei'
        elif stem.endswith('ç'):
            past[0] = stem[:-1] + 'cei'
    else:
        vowel = ending[0]
        present = [stem + 'o', stem + 'e', stem + vowel + 'mos', stem + 'em']
        past = [stem + 'i', stem + ('eu' if ending == 'er' else 'iu'), stem + vowel + 'mos', stem + vowel + 'ram']
        if stem.endswith('c'):
            present[0] = stem[:-1] + 'ço'
    return present, past


def expected_answers(verb, tense, person):
    i = PERSONS.index(person)
    present, past = regular_forms(verb)
    future_stem = verb
    if verb in IRREGULAR:
        irr_present, irr_past, irr_stem = IRREGULAR[verb]
        present = irr_present
        past = irr_past or past
        future_stem = irr_stem or verb
    if tense == 'presente':
        return {present[i]}, set()
    if tense == 'pretérito perfeito':
        return {past[i]}, set()
    aux = ['vou', 'vai', 'vamos', 'vão'][i]
    simple = future_stem + ['ei', 'á', 'emos', 'ão'][i]
    if verb == 'ir':
        # "Eu vou ao cinema" is standard; "vou ir" is allowed only for motion (see DESIGN.md)
        return {simple, aux}, {aux + ' ir'}
    return {simple, f'{aux} {verb}'}, set()


def keys_in(sentence):
    return [(m.group(2) or m.group(1)).lower() for m in MARKUP.finditer(sentence)]


# Common Brazilian first names allowed as sentence subjects (see DESIGN.md, Subjects)
NAMES = {
    'Ana', 'Maria', 'Beatriz', 'Camila', 'Fernanda', 'Juliana', 'Larissa', 'Mariana', 'Gabriela', 'Letícia',
    'Júlia', 'Amanda', 'Bruna', 'Carolina', 'Patrícia', 'Aline', 'Vitória', 'Isabela', 'Luana', 'Carla',
    'Clara', 'Joana', 'Lúcia', 'Laura', 'Sofia', 'Rafaela',
    'João', 'Pedro', 'Lucas', 'Gabriel', 'Rafael', 'Bruno', 'Felipe', 'Gustavo', 'Tiago', 'Mateus',
    'Carlos', 'Paulo', 'José', 'Marcos', 'Ricardo', 'Rodrigo', 'Diego', 'Eduardo', 'André', 'Leonardo',
    'Daniel', 'Vinícius', 'Henrique', 'Miguel', 'Luiz', 'Francisco',
}
SUBJECT_PRONOUNS = {'ele': {'ele', 'ela', 'você', 'a gente'}, 'eles': {'eles', 'elas', 'vocês'}, 'nós': {'nós'}}
SUBJECT_WORDS = {'O', 'A', 'Os', 'As', 'Meu', 'Minha', 'Meus', 'Minhas', 'Seu', 'Sua', 'Seus', 'Suas', 'Nosso',
                 'Nossa', 'Um', 'Uma', 'Muitos', 'Muitas', 'Todos', 'Todas', 'Eu', 'Ele', 'Ela', 'Você', 'Nós',
                 'Eles', 'Elas', 'Vocês'}
MAX_NAME_SHARE = 0.10


def subject_of(sentence):
    """The words before the blank, after any leading clause ("Se vocês quiserem, {blank}")."""
    text = MARKUP.sub(lambda m: m.group(1), sentence.split('{blank}')[0])
    return text.split(',')[-1].split()


def subject_kind(words, person):
    names = [w for w in words if w in NAMES]
    if names and (person != 'nós' or 'eu' in (w.lower() for w in words)):
        return 'named'
    core = ' '.join(w for w in words if not w.islower() or w in ('a', 'gente', 'eu', 'ele', 'ela', 'você', 'nós',
                                                             'eles', 'elas', 'vocês')).lower()
    if core in SUBJECT_PRONOUNS.get(person, ()):
        return 'pronoun'
    return 'other'


def main():
    errors = []

    def fail(where, message):
        errors.append(f'{where}: {message}')

    def check_format(path, data):
        with open(path, encoding='utf-8') as f:
            text = f.read()
        if text != json.dumps(data, ensure_ascii=False, indent=2):
            fail(os.path.relpath(path, ROOT), 'not formatted as 2-space JSON without a trailing newline')

    with open(os.path.join(VERBS_DIR, 'index.json'), encoding='utf-8') as f:
        verbs = json.load(f)
    with open(DEFINITIONS, encoding='utf-8') as f:
        definitions = json.load(f)
    keywords, verbs_dictionary = definitions['keywords'], definitions['verbsDictionary']
    check_format(DEFINITIONS, definitions)

    files = {name[:-5] for name in os.listdir(VERBS_DIR) if name.endswith('.json') and name != 'index.json'}
    for extra in sorted(files - set(verbs)):
        fail(f'{extra}.json', 'verb file not listed in index.json')

    used_keywords = set()
    name_counts = {}
    for verb in verbs:
        if verb not in verbs_dictionary:
            fail(verb, 'missing from verbsDictionary')
        path = os.path.join(VERBS_DIR, f'{verb}.json')
        if not os.path.exists(path):
            fail(verb, 'listed in index.json but has no file')
            continue
        with open(path, encoding='utf-8') as f:
            data = json.load(f)
        check_format(path, data)

        counts = {}
        for problem in data['problems']:
            cell = (problem['tense'], problem.get('person'))
            counts[cell] = counts.get(cell, 0) + 1
        if verb == 'haver':
            if any(person != 'ele' for _, person in counts):
                fail(verb, 'haver is impersonal; every sentence must be ele')
        else:
            for tense in TENSES:
                for person in PERSONS:
                    n = counts.get((tense, person), 0)
                    if n != PER_PERSON_PER_TENSE:
                        fail(verb, f'{n} {person} sentences in {tense} (need {PER_PERSON_PER_TENSE})')
                    if person in SUBJECT_PRONOUNS:
                        kinds = {subject_kind(subject_of(p['sentence']), person)
                                 for p in data['problems'] if p['tense'] == tense and p.get('person') == person}
                        for kind in ('named', 'pronoun'):
                            if kind not in kinds:
                                fail(verb, f'no {kind} {person} subject in {tense}')

        for i, problem in enumerate(data['problems']):
            if verb == 'haver':
                break
            for word in subject_of(problem['sentence']):
                if word[0].isupper() and word not in NAMES and word not in SUBJECT_WORDS:
                    fail(f'{verb}#{i}', f'subject name {word!r} is not in NAMES')
                elif word in NAMES:
                    name_counts[word] = name_counts.get(word, 0) + 1

        for i, problem in enumerate(data['problems']):
            where = f'{verb}#{i}'
            sentence, tense, person = problem['sentence'], problem['tense'], problem.get('person')
            if problem['verb'] != verb:
                fail(where, f'verb field is {problem["verb"]!r}')
            if sentence.count('{blank}') != 1:
                fail(where, 'sentence must contain exactly one {blank}')
            if tense not in TENSES:
                fail(where, f'unknown tense {tense!r}')
                continue
            if person not in PERSONS:
                fail(where, f'unknown person {person!r}')
                continue

            answers = {a.lower() for a in problem['answers']}
            required, optional = expected_answers(verb, tense, person)
            if not required <= answers or answers - required - optional:
                fail(where, f'answers {sorted(answers)} should be {sorted(required)}'
                     + (f' (optionally {sorted(optional)})' if optional else ''))

            keys = keys_in(sentence)
            if not keys:
                fail(where, 'no highlighted vocabulary')
            if len(keys) > MAX_HIGHLIGHTS:
                fail(where, f'{len(keys)} highlights (max {MAX_HIGHLIGHTS})')
            for key in keys:
                if key in keywords:
                    used_keywords.add(key)
                elif key not in verbs_dictionary:
                    fail(where, f'highlight key {key!r} has no definition')

    for key in sorted(set(keywords) - used_keywords):
        fail(f'keyword {key!r}', 'not used by any sentence')
    for key, entry in keywords.items():
        if not (entry.get('description') and entry.get('en', {}).get('translation') and entry['en'].get('description')):
            fail(f'keyword {key!r}', 'needs description, en.translation and en.description')

    total_names = sum(name_counts.values())
    for name, n in sorted(name_counts.items()):
        if n > MAX_NAME_SHARE * total_names:
            print(f'warning: {name} is {n} of {total_names} named subjects; spread names more evenly')

    if errors:
        print('\n'.join(errors))
        print(f'\n{len(errors)} problem(s) found')
        sys.exit(1)
    print(f'OK: {len(verbs)} verbs, {len(keywords)} keywords')


if __name__ == '__main__':
    main()
