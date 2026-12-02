# Decade Distribution

This view counts how many numbers fall in each block of ten.

## Where to find it

- **Desktop**: Analysis tab, view "Decade Distribution". The filter `breadth` in `engine/modules/harmony.py` uses the same idea.

## What it computes

The pool is cut into blocks of ten, starting at the lowest number. For a pool 1 to 60 the blocks are 01-10, 11-20, up to 51-60. For every number in every loaded draw, the view adds 1 to its block. The chart marks the block with the highest count and the block with the lowest count. The table lists the counts of all blocks.

The last block can be shorter. For a pool 1 to 25 the blocks are 01-10, 11-20, and 21-25.

## The expected values

A block of $b$ numbers holds on average $k \cdot b / N$ numbers of a draw. In Mega-Sena each block holds 1.0 number per draw.

## How to read it

The block counts of a long history are close to uniform. The highest and lowest blocks change from sample to sample. The `breadth` filter asks that a ticket touch several blocks. That is a spread rule for the ticket, not a prediction.

## Code

`desktop/src/tabs/analysis.py`.
