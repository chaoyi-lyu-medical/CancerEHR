import pandas as pd
import json
import string
from utils import translate_column, translate_column_name
def encode_patient_ids(df,label:str):
    with open(f'patient_id_mapping_{label}.json', 'r') as f:
        id_mapping = json.load(f)
    df['Medical record number'] = df['Medical record number'].astype(str)
    df['Medical record number'] = df['Medical record number'].map(id_mapping)

    return df

def split_lab_test_csv(lab_test_df,label:str):
    # Read patient_info.csv file

    # Anonymize medical record number
    lab_test_df = encode_patient_ids(lab_test_df,label)
    
    # save to csv
    return lab_test_df

def select_df(df:pd.DataFrame):
    columns = df.columns
    drop_columns = columns[-20:] 
    print(drop_columns)
    df = df.drop(columns=drop_columns)
    df = df.drop(columns=['检查时间'])
    df = translate_column_name(df)
    df = translate_column(df, 'Main surgical operation name')
    unique_farewell = df['Farewell'].unique()
    farewell_mapping = {addr: f"farewell_{i+1:03d}" for i, addr in enumerate(unique_farewell)}
    df['Farewell'] = df['Farewell'].map(farewell_mapping)
    tmp_df = df['Admission department'].str.split('病区',expand=True)[0].str.split('')
    num_dict = {'一':1, '二':2, '三':3, '四':4, '五':5, '六':6, '七':7, }
    unique_department = tmp_df.str[:-2].str.join('').unique()
    tmp_list  = []
    for i in list(string.ascii_uppercase):
        for j in list(string.ascii_uppercase):
            tmp_list.append(i+j)
    department_dict = {}
    for i, j in zip(unique_department, tmp_list):
        department_dict[i] = j
    df['encode_1'] = tmp_df.str[:-2].str.join('').map(department_dict)
    df['encode_2'] = tmp_df.str[-2].map(num_dict)
    df['encode_2']=df['encode_2'].fillna(0).astype(int).astype(str)
    df['Admission department'] = df[['encode_1', 'encode_2']].stack().groupby(level=0).agg(''.join)
    df = df.drop('encode_2', axis=1)
    df = df.drop('encode_1', axis=1)
    print(df.head())
    return df

split_lab_test_csv(select_df(pd.read_csv('./data/final_preprocessed_data.csv')),'old').to_csv('lab_test_old.csv', index=False)
