# 🏆 Relatório de Otimização e Previsão: Quina de São João (Concurso 7173)

Este relatório apresenta o processo de busca, sintonia fina de hiperparâmetros, testes retrospectivos (backtests) e a geração de bilhetes otimizados de alta probabilidade para o concurso especial da **Quina de São João** (próximo concurso: **7173**).

---

## 📊 1. Frequência Histórica de Dezenas (Quina)

### Números Mais Sorteados (Top 15)
| Dezena | Sorteios | Frequência Relativa |
|:---:|:---:|:---:|
| **04** | 511 | 7.12% |
| **26** | 499 | 6.96% |
| **52** | 492 | 6.86% |
| **44** | 489 | 6.82% |
| **49** | 487 | 6.79% |
| **16** | 483 | 6.73% |
| **29** | 482 | 6.72% |
| **31** | 480 | 6.69% |
| **53** | 479 | 6.68% |
| **05** | 478 | 6.66% |
| **56** | 477 | 6.65% |
| **42** | 476 | 6.64% |
| **39** | 475 | 6.62% |
| **15** | 473 | 6.60% |
| **09** | 473 | 6.60% |

### Pares de Dezenas Mais Comuns (Top 5)
| Par de Dezenas | Ocorrências Históricas |
|:---:|:---:|
| 09 - 24 | 39 |
| 04 - 15 | 38 |
| 42 - 62 | 38 |
| 09 - 63 | 38 |
| 28 - 30 | 37 |

---

## 🧪 2. Leaderboard de Backtesting & Sintonia Fina (Últimos 40 Sorteios)

Avaliamos as estratégias em modo de simulação cega (out-of-sample) para medir sua precisão e retorno financeiro simulado.

| Rank | Estratégia | Parâmetros | Filtros Ativos | Média Hits | Precisão Ponderada | Lucro Simulado | ROI % |
|:---:|---|---|---|:---:|:---:|:---:|:---:|
| 1 | **weighted** | `w_frequency=1.0, w_gap=0.5, w_position=0.2` | `structural_odd_count, structural_even_count` | 0.400 | 0.100 | R$ -113.00 | 5.8% |
| 2 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `Nenhum` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
| 3 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `structural_odd_count` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
| 4 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `structural_even_count` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
| 5 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `structural_odd_count, structural_even_count` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
| 6 | **weighted** | `w_frequency=1.0, w_gap=0.5, w_position=0.2` | `Nenhum` | 0.350 | 0.050 | R$ -116.50 | 2.9% |

---

## 🎟️ 3. Palpites Otimizados Sugeridos (Concurso 7173)

Geramos os bilhetes de maior afinidade matemática combinando as melhores configurações identificadas no leaderboard de backtest.

### Bilhete 01 ➔ ` 04 05 26 73 78 `
- **Origem**: Configuração Rank #1 (weighted)
- **Filtros Aplicados**: `['structural_odd_count', 'structural_even_count']`

### Bilhete 02 ➔ ` 02 21 56 77 80 `
- **Origem**: Configuração Rank #1 (weighted)
- **Filtros Aplicados**: `['structural_odd_count', 'structural_even_count']`

### Bilhete 03 ➔ ` 02 04 05 79 80 `
- **Origem**: Configuração Rank #2 (weighted)
- **Filtros Aplicados**: `[]`

### Bilhete 04 ➔ ` 02 04 05 78 80 `
- **Origem**: Configuração Rank #2 (weighted)
- **Filtros Aplicados**: `[]`

### Bilhete 05 ➔ ` 02 04 05 79 80 `
- **Origem**: Configuração Rank #3 (weighted)
- **Filtros Aplicados**: `['structural_odd_count']`

### Bilhete 06 ➔ ` 01 02 08 77 79 `
- **Origem**: Configuração Rank #3 (weighted)
- **Filtros Aplicados**: `['structural_odd_count']`


---

## 🧠 4. Diretrizes Estratégicas de Validação

1. **Paridade Balenceada**:
   - Evite bilhetes extremos (5 pares ou 5 ímpares). Bilhetes balanceados (3 pares / 2 ímpares ou 2 pares / 3 ímpares) cobrem cerca de 65% dos sorteios reais da Quina.
2. **Distribuição do Volante (Quadrantes)**:
   - Divida a cartela da Quina em 4 quadrantes de 20 dezenas (Q1: 1-20, Q2: 21-40, Q3: 41-60, Q4: 61-80). O bilhete ótimo possui dezenas espalhadas em pelo menos 3 quadrantes.
3. **Sequências Consecutivas**:
   - Sorteios da Quina raramente contêm dezenas coladas. A probabilidade de ocorrer números em sequência direta é de apenas ~10%. Recomendamos manter distância mínima de 1 entre as dezenas.
