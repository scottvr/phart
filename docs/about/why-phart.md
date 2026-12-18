# Why "PHART"?

The acronym was a fortuitous accident from the non-abbreviated words that the letters represent: **Python Hierarchical ASCII Rendering Tool**.

## Really, why?

When I point out that phart is not a Perl or a PHP webapp, it may appear that I am
_throwing shade_ at the existing solutions, but it is meant in a good-hearted way.
Wrapping the OG perl Graph::Easy is a straightforward way to go about it, and a web interface to the same is a project I might create as well, but it is no
longer a certainty that a system you are working on will have Perl installed these days,
and spinning up a Docker container in order to add ascii line art graph visualizations to
a python tool seemed a bit excessive, _even for me._

Also, I'm not sure how I didn't find _pydot2ascii_ - which is native python - when I first
looked for a solution, but even if I had, it may not have obvious to me that I could have
exported my NX DAG to DOT, and then used pydot2ascii to go from DOT to an ascii diagram.

So, for better or worse, we have PHART, and the ability to render a NX digraph in ASCII and Unicode, to read a DOT file, read GraphML, and a few other things in a well-tested Python module published to PyPi. I hope you find it useful.
