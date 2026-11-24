import pstats

profile = 'profile.txt' # profile_no_filtering.txt

p = pstats.Stats(profile)
p.sort_stats('cumulative').print_stats(50)