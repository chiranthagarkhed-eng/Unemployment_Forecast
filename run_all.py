import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent/'src'))

import collect_data, build_database, features, eda, models, evaluate
def main():
    parser = argparse.ArgumentParser(description = 'Run the full unemmployment forecasting code')
    parser.add_argument( '--skip-download', action = 'store_true', help = 'Use exisiting CSVs in data/raw instead of calling API')
    args = parser.parse_args()

    if not args.skip_download:
        collect_data.main()
    else:
        print('Using existing CSVs in data/raw')
    print('Building database')
    build_database.main()
    print('Building features')
    features.make_model_dataset()
    print('Running EDA')
    eda.main()
    print('Running models')
    models.main()
    print('Evaluating results')
    evaluate.main()
    print('All done!')

if __name__ == '__main__':
    main()
